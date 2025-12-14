import json
import os
import time

import streamlit as st
from dotenv import load_dotenv

# 引用我們寫好的核心模組
from core.architect import WorldArchitect
from core.engine import StoryEngine
from core.exporter import StoryExporter

# 載入環境變數
load_dotenv()

# ================= 頁面設定 =================
st.set_page_config(page_title="World Log Simulator", page_icon="📜", layout="wide")

# 自訂 CSS
st.markdown(
    """
<style>
    .reportview-container { background: #fdfbf7; }
    .stTextArea textarea { font-size: 16px; }
    .phase-header {
        font-size: 24px;
        font-weight: bold;
        color: #2c3e50;
        border-bottom: 2px solid #2c3e50;
        margin-top: 20px;
        margin-bottom: 10px;
        padding-bottom: 5px;
    }
    .event-card {
        background-color: white;
        padding: 20px;
        border-radius: 10px;
        box-shadow: 0 2px 5px rgba(0,0,0,0.05);
        margin-bottom: 15px;
        border-left: 5px solid #2c3e50;
    }
</style>
""",
    unsafe_allow_html=True,
)


# ================= 輔助函式 =================
def get_phase_number(world_data, phase_name):
    """從世界資料中查找目前的階段是第幾章"""
    if not world_data or "story_arc" not in world_data:
        return "?"
    try:
        phases = world_data["story_arc"]["phases"]
        for i, p in enumerate(phases):
            if p["name"] == phase_name:
                return i + 1
    except:
        pass
    return "?"


# ================= Session State 初始化 =================
if "engine" not in st.session_state:
    st.session_state.engine = None
if "world_data" not in st.session_state:
    st.session_state.world_data = None
if "logs" not in st.session_state:
    st.session_state.logs = []
if "is_simulating" not in st.session_state:
    st.session_state.is_simulating = False

# ================= 側邊欄：設定區 =================
with st.sidebar:
    st.header("⚙️ 世界生成設定")

    api_key_input = st.text_input(
        "OpenAI API Key", value=os.getenv("OPENAI_API_KEY", ""), type="password"
    )
    if api_key_input:
        os.environ["OPENAI_API_KEY"] = api_key_input

    model_name = st.selectbox("選擇模型", ["gpt-4o-mini", "gpt-3.5-turbo"], index=0)

    st.divider()

    total_turns = st.slider("歷史長度 (回合數)", min_value=5, max_value=30, value=12)
    simulation_speed = st.slider("模擬速度 (秒/回合)", 0.5, 3.0, 1.0)

    st.divider()
    st.info("💡 提示：輸入世界觀後點擊「初始化世界」，確認設定無誤後再開始模擬。")

# ================= 主畫面 =================

st.title("📜 World Log Simulator")
st.caption("基於大型語言模型的文明編年史生成器")

# --- 第一步：輸入世界觀 ---
if st.session_state.engine is None:
    st.subheader("1. 定義你的世界")
    user_input = st.text_area(
        "請輸入世界觀描述",
        height=150,
        placeholder="例如：2077年，人類意識上傳雲端後的廢土世界，僅存的生物試圖奪回地球控制權...",
    )

    if st.button("🚀 初始化世界架構", type="primary"):
        if not api_key_input:
            st.error("請先在左側輸入 OpenAI API Key")
        elif not user_input:
            st.warning("請輸入世界觀描述")
        else:
            with st.spinner("正在建構歷史與文明規則... (Architect Phase)"):
                try:
                    from openai import OpenAI

                    client = OpenAI(api_key=api_key_input)

                    architect = WorldArchitect(client, model_name)
                    st.session_state.world_data = architect.initialize_world(
                        user_input, total_turns
                    )

                    # 初始化引擎但不開始跑
                    st.session_state.engine = StoryEngine(
                        client, model_name, st.session_state.world_data
                    )
                    st.session_state.logs = []
                    st.rerun()
                except Exception as e:
                    st.error(f"發生錯誤: {e}")

# --- 第二步：模擬監控 ---
else:
    world_details = st.session_state.world_data["world_details"]
    target_ending = st.session_state.world_data["story_arc"]["target_ending"]

    with st.expander("🌍 查看世界架構與數值設定 (上帝視角)", expanded=False):
        st.markdown(f"**世界背景**：{world_details}")
        st.markdown(f"**預測結局**：{target_ending}")
        st.json(st.session_state.world_data["stats"])
        st.json(st.session_state.world_data["story_arc"])

    col1, col2, col3 = st.columns([1, 1, 2])
    with col1:
        start_btn = st.button(
            "▶️ 開始/繼續模擬", disabled=st.session_state.is_simulating
        )
    with col2:
        reset_btn = st.button("🔄 重置世界")

    if reset_btn:
        st.session_state.engine = None
        st.session_state.world_data = None
        st.session_state.logs = []
        st.rerun()

    st.divider()
    log_container = st.container()

    # --- 模擬迴圈邏輯 ---
    if start_btn:
        st.session_state.is_simulating = True
        engine = st.session_state.engine

        progress_bar = st.progress(0)
        status_text = st.empty()

        max_safety = 50
        current_step = 0

        while current_step < max_safety:
            has_next = engine.step()
            st.session_state.logs = engine.logs
            last_log = engine.logs[-1]

            with log_container:
                if (
                    len(engine.logs) == 1
                    or engine.logs[-2]["phase"] != last_log["phase"]
                ):
                    # 修正點 1: 使用 get_phase_number
                    phase_idx = get_phase_number(
                        st.session_state.world_data, last_log["phase"]
                    )
                    st.markdown(
                        f"<div class='phase-header'>第 {phase_idx} 紀元：{last_log['phase']}</div>",
                        unsafe_allow_html=True,
                    )

                with st.chat_message("assistant", avatar="📜"):
                    st.write(last_log["event"])
                    with st.expander("數值變動 (上帝視角)"):
                        st.caption(f"焦點: {last_log['director_note']}")
                        cols = st.columns(
                            len(last_log["changes"]) if last_log["changes"] else 1
                        )
                        if last_log["changes"]:
                            for idx, (k, v) in enumerate(last_log["changes"].items()):
                                cols[idx].metric(k, f"{v:+}", delta_color="inverse")
                        else:
                            st.write("無顯著數值變化")

            current_total_turns = len(engine.logs)
            progress = min(current_total_turns / total_turns, 1.0)
            progress_bar.progress(progress)
            status_text.text(f"正在生成歷史... (Turn {current_total_turns})")

            if engine.current_phase_index == len(engine.arc["phases"]) - 1:
                final_phase_len = engine.arc["phases"][engine.current_phase_index].get(
                    "estimated_turns", 3
                )
                if engine.phase_turn_count >= final_phase_len:
                    status_text.success("歷史模擬完成！")
                    st.session_state.is_simulating = False
                    break

            if not has_next:
                break

            time.sleep(simulation_speed)
            current_step += 1

        st.rerun()

    # --- 如果有 Log，顯示歷史紀錄 ---
    if st.session_state.logs and not start_btn:
        for i, log in enumerate(st.session_state.logs):
            prev_phase = st.session_state.logs[i - 1]["phase"] if i > 0 else None

            if log["phase"] != prev_phase:
                # 修正點 2: 使用 get_phase_number，不依賴 engine
                phase_idx = get_phase_number(st.session_state.world_data, log["phase"])
                st.markdown(
                    f"<div class='phase-header'>第 {phase_idx} 紀元：{log['phase']}</div>",
                    unsafe_allow_html=True,
                )

            with st.chat_message("assistant", avatar="📜"):
                st.markdown(log["event"])

    # --- 匯出功能 ---
    if st.session_state.logs:
        st.divider()
        st.subheader("📥 匯出編年史")

        exporter = StoryExporter()
        html_path = exporter.export_to_html(
            st.session_state.logs, st.session_state.world_data, "temp_chronicle.html"
        )

        with open(html_path, "rb") as file:
            btn = st.download_button(
                label="下載 HTML 電子書 (可轉 PDF)",
                data=file,
                file_name="Chronicle.html",
                mime="text/html",
            )
