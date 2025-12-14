import json
import random

from openai import OpenAI

from core.utils import parse_json_garbage


class StoryEngine:
    def __init__(self, client: OpenAI, model_name: str, world_data):
        self.client = client
        self.model = model_name
        self.world_details = world_data["world_details"]
        self.stats = world_data["stats"]
        self.arc = world_data["story_arc"]

        self.logs = []
        self.current_phase_index = 0
        self.phase_turn_count = 0

        # 新增：焦點領域池，用來強制輪替視角
        self.focus_domains = [
            "經濟貿易 (Economic)",
            "宗教信仰 (Religious)",
            "軍事武裝 (Military)",
            "科技工藝 (Technological)",
            "文化藝術 (Cultural)",
            "政治權力 (Political)",
            "生態環境 (Ecological)",
            "底層生活 (Daily Life)",
        ]
        self.last_focus = ""

    def _apply_passive_decay(self):
        """數值自然衰減"""
        decay_log = {}
        for key, stat in self.stats.items():
            decay = stat.get("decay", 0)
            if decay > 0:
                old_val = stat["value"]
                stat["value"] = max(0, stat["value"] - decay)
                if stat["value"] != old_val:
                    decay_log[key] = -decay
        return decay_log

    def _get_pacing_instruction(self, current_turn, estimated_total):
        progress = current_turn / max(1, estimated_total)
        if progress < 0.4:
            return "【時期初期 - 鋪陳】介紹此時期特有的新現象或制度，不要急著破壞現狀。"
        elif progress < 0.8:
            return "【時期中期 - 發展】事件必須具體化。某個具體的衝突、發明或災難發生了，並改變了局勢。"
        else:
            return "【時期末期 - 轉折】舊秩序開始崩潰，發生了導致下一個歷史階段到來的決定性事件。"

    def _generate_historian_focus(self, context_summary):
        """
        強制輪替焦點，避免鬼打牆
        """
        current_phase = self.arc["phases"][self.current_phase_index]
        estimated = current_phase.get("estimated_turns", 5)
        pacing_instruction = self._get_pacing_instruction(
            self.phase_turn_count, estimated
        )

        # 隨機抽出兩個領域，讓 AI 二選一，增加多樣性但保持控制
        suggested_domains = random.sample(self.focus_domains, 2)

        prompt = f"""
        目前歷史時期：【{current_phase["name"]}】({current_phase["tone"]})
        配速階段：{pacing_instruction}

        目前社會指標：{json.dumps(self.stats, ensure_ascii=False)}

        【上一回合的焦點】：{self.last_focus} (請避免再次重複此主題)
        【建議切入點】：請從「{suggested_domains[0]}」或「{suggested_domains[1]}」中選擇一個作為本次紀錄的核心。

        你是「歷史觀點指導」。請決定下一個歷史紀錄的「具體事件焦點」。
        規則：
        1. 必須提出一個「具體」的事件構想（例如：不要說「經濟下滑」，要說「糧食價格暴漲引發搶糧」）。
        2. 嚴格禁止重複上一回合的概念。
        """

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.8,
        )
        return response.choices[0].message.content

    def _generate_chronicle_entry(self, focus_note, context_summary):
        """
        史官撰寫
        """
        prompt = f"""
        世界背景：{self.world_details}
        近期歷史事件 (絕對禁止重複)：
        {context_summary}

        【本次歷史焦點】：{focus_note}

        請撰寫一條「編年史紀錄 (Chronicle Entry)」。

        【寫作規則】：
        1. **拒絕廢話**：不要寫「隨著時間推移...」、「委員會注意到...」這種空泛的開頭。直接描述發生的事件。
        2. **具體細節**：創造具體的地名、法案名稱、派系名稱或物品名稱。
        3. **推進時間**：這是一個新的事件，必須比上一個事件在時間軸上更進一步。
        4. **禁止數值**：完全隱藏背後的遊戲數值，用史書筆法描寫。
        5. **差異化**：如果上文已經提過抗議，這次就不要再寫抗議，改寫政府的具體回應，或是糧食減產的具體數據報告。

        格式 (JSON)：
        {{
            "event_text": "歷史紀錄文本（約 100-150 字，像《史記》或《羅馬帝國衰亡史》的筆觸）",
            "stat_changes": {{ "指標名稱": -2 }},
            "phase_completed": true/false
        }}
        """

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=0.85,  # 提高隨機性
        )
        return parse_json_garbage(response.choices[0].message.content)

    def step(self):
        # 0. Context (只取最近 2 筆，避免過多舊資訊干擾，同時加上標籤提醒 AI 這是舊聞)
        recent_logs = self.logs[-2:]
        context_summary = (
            "\n".join([f"[已發生]: {l['event']}" for l in recent_logs])
            if recent_logs
            else "紀元開始。"
        )

        # 1. Decay
        passive_changes = self._apply_passive_decay()

        # 2. Historian Focus
        focus_note = self._generate_historian_focus(context_summary)
        self.last_focus = focus_note
        print(f"   (歷史焦點: {focus_note})")

        # 3. Chronicler Write
        event_data = self._generate_chronicle_entry(focus_note, context_summary)

        if not event_data:
            return False

        # 4. Stats Update
        active_changes = event_data.get("stat_changes", {})
        valid_changes = {}
        for k, v in active_changes.items():
            if k in self.stats:
                self.stats[k]["value"] = max(0, min(100, self.stats[k]["value"] + v))
                valid_changes[k] = v

        # 5. Log
        full_log = {
            "turn": len(self.logs) + 1,
            "phase": self.arc["phases"][self.current_phase_index]["name"],
            "director_note": focus_note,
            "event": event_data["event_text"],
            "stats_snapshot": {k: v["value"] for k, v in self.stats.items()},
            "changes": {**passive_changes, **valid_changes},
        }
        self.logs.append(full_log)
        self.phase_turn_count += 1

        print(f"[{full_log['phase']}] {full_log['event'][:30]}...")

        # 6. Pacing & Transition Logic
        phase_config = self.arc["phases"][self.current_phase_index]
        estimated = phase_config.get("estimated_turns", 4)
        min_turns = int(estimated * 0.8)
        max_turns = int(estimated * 1.5)
        writer_complete = event_data.get("phase_completed", False)

        can_transition = False
        if self.phase_turn_count >= max_turns:
            can_transition = True
        elif self.phase_turn_count >= min_turns and writer_complete:
            can_transition = True

        if can_transition and (self.current_phase_index < len(self.arc["phases"]) - 1):
            print(
                f"   >> 歷史時期更迭：進入【{self.arc['phases'][self.current_phase_index + 1]['name']}】"
            )
            self.current_phase_index += 1
            self.phase_turn_count = 0

        return True

    def run_loop(self):
        print(f"開始編寫歷史... 最終局勢預測：{self.arc['target_ending']}")
        max_total_turns = 50
        steps = 0
        while steps < max_total_turns:
            steps += 1
            self.step()
            if self.current_phase_index == len(self.arc["phases"]) - 1:
                final_len = self.arc["phases"][self.current_phase_index].get(
                    "estimated_turns", 3
                )
                if self.phase_turn_count >= final_len:
                    break
        return self.logs
