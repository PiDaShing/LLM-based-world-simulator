from openai import OpenAI


class ChronicleEditor:
    def __init__(self, client: OpenAI, model_name: str):
        self.client = client
        self.model = model_name

    def polish_story(self, raw_logs, world_setting):
        """
        將原始 Log 串接並潤飾成一篇連貫的短篇小說/編年史
        """
        print(">> [Editor] 正在潤飾故事文本...")

        # 將 Log 轉換為純文字草稿
        draft = ""
        for log in raw_logs:
            draft += f"事件：{log['event']}\n(背景狀態：{log['stats_snapshot']})\n"

        prompt = f"""
        以下是根據模擬器生成的原始事件紀錄。
        世界觀：{world_setting}

        你的任務是擔任「總編輯」，將這些零散的事件重寫為一篇連貫、優美、具有文學性的「編年史」或「短篇小說」。

        規則：
        1. 去除所有數值描述，用文字表現狀態（例如：不要寫「氧氣剩 10%」，要寫「呼吸變得困難，空氣混濁不堪」）。
        2. 加強段落之間的過渡，讓因果關係更自然。
        3. 保持世界觀的沉浸感。

        原始紀錄：
        {draft}
        """

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
        )
        return response.choices[0].message.content
