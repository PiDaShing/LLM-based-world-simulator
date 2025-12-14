import datetime
import os


class StoryExporter:
    def __init__(self):
        # 定義 CSS 樣式 (更簡潔的史書風格)
        self.css = """
        <style>
            body {
                font-family: "Noto Serif TC", "Songti TC", "PMingLiU", serif;
                line-height: 2.0; /* 增加行距，提升閱讀質感 */
                color: #2c3e50;
                max-width: 800px;
                margin: 0 auto;
                padding: 60px 40px;
                background-color: #fdfbf7;
            }
            h1.title {
                text-align: center;
                font-size: 2.8em;
                margin-bottom: 20px;
                color: #1a1a1a;
                font-weight: bold;
                letter-spacing: 2px;
            }
            .meta {
                text-align: center;
                color: #888;
                font-size: 0.9em;
                margin-bottom: 80px;
                border-bottom: 1px solid #eee;
                padding-bottom: 30px;
                font-style: italic;
            }
            h2.phase-title {
                margin-top: 80px;
                margin-bottom: 40px;
                text-align: center;
                font-size: 1.8em;
                border-bottom: 2px solid #2c3e50;
                padding-bottom: 15px;
                font-weight: normal;
                page-break-before: always;
            }
            .event-box {
                margin-bottom: 40px;
                text-align: justify;
                text-indent: 2em; /* 首行縮排，更像書籍 */
            }
            .turn-label {
                /* 隱藏回合數標籤，讓它看起來完全不像遊戲 Log */
                display: none;
            }
            .footer {
                margin-top: 100px;
                text-align: center;
                font-size: 0.8em;
                color: #ccc;
                border-top: 1px solid #eee;
                padding-top: 20px;
            }
        </style>
        """

    def export_to_html(self, logs, world_data, filename="story.html"):
        """將 Log 轉換為純文字編年史 HTML"""

        # 準備 HTML 頭部
        html_content = f"""
        <!DOCTYPE html>
        <html lang="zh-TW">
        <head>
            <meta charset="UTF-8">
            <title>文明編年史</title>
            {self.css}
        </head>
        <body>
            <h1 class="title">文明興衰錄</h1>
            <div class="meta">
                <p>世界觀設定：{world_data.get("world_details", "未定義")}</p>
                <p>紀錄時間：{datetime.datetime.now().strftime("%Y-%m-%d")}</p>
            </div>
        """

        current_phase = None

        for log in logs:
            # 章節標題
            if log["phase"] != current_phase:
                current_phase = log["phase"]
                phase_idx = self._get_phase_index(world_data, current_phase)
                html_content += (
                    f'<h2 class="phase-title">第 {phase_idx} 紀元：{current_phase}</h2>'
                )

            # 處理換行
            event_html = log["event"].replace("\n", "<br>")

            # 完全移除數值顯示邏輯
            # 只保留純文字敘述
            html_content += f"""
            <div class="event-box">
                <p>{event_html}</p>
            </div>
            """

        # 結尾
        html_content += """
            <div class="footer">本史料由自動化觀測系統生成</div>
        </body>
        </html>
        """

        output_path = os.path.join("outputs", filename)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html_content)

        return output_path

    def _get_phase_index(self, world_data, phase_name):
        try:
            phases = world_data["story_arc"]["phases"]
            for i, p in enumerate(phases):
                if p["name"] == phase_name:
                    return i + 1
        except:
            pass
        return "X"
