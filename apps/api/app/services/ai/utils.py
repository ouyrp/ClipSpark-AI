import base64
import json
import re
from pathlib import Path


def image_to_data_url(path: str) -> str:
    data = Path(path).read_bytes()
    encoded = base64.b64encode(data).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


def parse_json_object(text: str) -> dict:
    cleaned = _clean_json_text(text)
    try:
        data = json.loads(cleaned)
        return data if isinstance(data, dict) else {"items": data}
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, flags=re.S)
        if match:
            try:
                data = json.loads(match.group(0))
                return data if isinstance(data, dict) else {"items": data}
            except json.JSONDecodeError:
                pass
        return {"summary": text[:500], "scenes": []}


def extract_plan_list(data: dict) -> list[dict]:
    for key in ("plans", "schemes", "items", "results"):
        value = data.get(key)
        if isinstance(value, list):
            return [item for item in value if isinstance(item, dict)]
    return []


def _clean_json_text(text: str) -> str:
    value = (text or "").strip()
    if value.startswith("```"):
        value = re.sub(r"^```(?:json)?", "", value, flags=re.I).strip()
        value = re.sub(r"```$", "", value).strip()
    return value
