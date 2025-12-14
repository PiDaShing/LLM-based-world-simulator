import json

from openai import OpenAI

from core.utils import parse_json_garbage


class WorldArchitect:
    def __init__(self, client: OpenAI, model_name: str):
        self.client = client
        self.model = model_name

    def initialize_world(self, user_input, total_turns=20):
        print(">> [Architect] 正在建構歷史與文明規則...")

        prompt = f"""
        使用者提供的世界觀核心：
        「{user_input}」

        任務目標：
        請以「宏觀歷史學家」的角度，建構這個世界的文明規則。

        1. 【豐富設定】：補充世界的宏觀背景（政治體制、經濟來源、社會階級、科技/魔法水平）。不要設定單一主角。
        2. 【文明指標】：定義 3-5 個反映社會整體狀態的數值（例如：社會秩序、資源儲備、科技水平、環境污染度）。
           - 包含 `decay` (自然衰減/消耗)。
        3. 【歷史分期 (Historical Eras)】：規劃一段約 {total_turns} 個時間單位的歷史進程。
           - 設定一個「最終歷史結局」（如：文明崩潰、革命成功、大遷徙）。
           - 將歷史分為數個「時期 (Era)」，而非劇情章節。

        請回傳嚴格的 JSON 格式：
        {{
            "world_details": "宏觀的世界背景描述...",
            "stats": {{
                "指標A": {{ "value": 100, "decay": 1, "description": "代表..." }}
            }},
            "story_arc": {{
                "target_ending": "歷史最終局勢",
                "phases": [
                    {{ "name": "黃金時代", "tone": "繁榮、穩定", "goal": "確立社會秩序", "estimated_turns": 4 }},
                    {{ "name": "衰退期", "tone": "動盪、資源匱乏", "goal": "矛盾浮現", "estimated_turns": 6 }},
                    ...
                ]
            }}
        }}
        """

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": "你是一位冷靜、客觀的歷史學家，專門記錄文明的興衰。",
                },
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.8,
        )

        return parse_json_garbage(response.choices[0].message.content)
