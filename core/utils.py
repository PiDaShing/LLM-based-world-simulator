import json
import re


def parse_json_garbage(text):
    """
    從 LLM 回傳的文字中提取 JSON 物件。
    解決 LLM 有時會包裹 ```json ... ``` 或加入雜訊的問題。
    """
    try:
        # 嘗試直接解析
        return json.loads(text)
    except json.JSONDecodeError:
        # 使用正則表達式尋找最外層的 {}
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except:
                pass
    return None
