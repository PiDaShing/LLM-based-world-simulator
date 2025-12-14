import json
import os

from dotenv import load_dotenv

from core.architect import WorldArchitect
from core.engine import StoryEngine
from core.exporter import StoryExporter

# 載入設定
load_dotenv()
API_KEY = os.getenv("OPENAI_API_KEY")
MODEL_NAME = "gpt-4o-mini"


def save_json(content, filename):
    with open(f"outputs/{filename}", "w", encoding="utf-8") as f:
        json.dump(content, f, ensure_ascii=False, indent=4)


def main():
    if not API_KEY:
        print("錯誤：請檢查 .env 檔案")
        return

    if not os.path.exists("outputs"):
        os.makedirs("outputs")

    from openai import OpenAI

    client = OpenAI(api_key=API_KEY)

    # ================= 1. 輸入階段 =================
    print("=== AI 世界模擬器啟動 ===")
    user_input = input("請輸入世界觀 (Enter 使用預設: 2050深海基地): ")
    if not user_input:
        user_input = (
            "2050年深海基地，氧氣供應系統開始出現異常，基地內有科學家、軍人與維修工。"
        )

    # ================= 2. 初始化階段 =================
    architect = WorldArchitect(client, MODEL_NAME)
    # 我們設定稍微長一點的回合數來測試配速
    world_data = architect.initialize_world(user_input, total_turns=15)

    save_json(world_data, "world_setting.json")
    print("\n[系統] 世界架構與劇本大綱已生成。")
    print(f"[系統] 目標結局：{world_data['story_arc']['target_ending']}")

    # ================= 3. 模擬階段 =================
    engine = StoryEngine(client, MODEL_NAME, world_data)
    raw_logs = engine.run_loop()

    save_json(raw_logs, "simulation_log.json")

    # ================= 4. 輸出階段 (取代原本的優化階段) =================
    print("\n[系統] 正在生成編年史文件...")
    exporter = StoryExporter()

    # 輸出 HTML (可直接轉 PDF)
    html_path = exporter.export_to_html(raw_logs, world_data, "Chronicle.html")

    print(f"\n=== 完成 ===")
    print(f"請打開以下檔案查看結果：")
    print(f" -> {html_path}")
    print(f"(提示：在瀏覽器打開 HTML 後，按 Ctrl+P 即可另存為排版完美的 PDF)")


if __name__ == "__main__":
    main()
