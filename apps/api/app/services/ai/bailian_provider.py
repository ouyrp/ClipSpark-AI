from openai import OpenAI
from openai import APITimeoutError

from app.core.config import get_settings
from app.services.ai.prompts import build_edit_plan_prompt
from app.services.ai.utils import extract_plan_list, image_to_data_url, parse_json_object


class BailianProvider:
    def __init__(self) -> None:
        settings = get_settings()
        self.model = settings.bailian_text_model
        self.vision_model = settings.bailian_vision_model
        self.client = OpenAI(
            api_key=settings.dashscope_api_key,
            base_url=settings.bailian_base_url,
            timeout=35,
        )

    def generate_edit_plans(self, context: dict) -> list[dict]:
        content = self._chat_json(
            model=self.model,
            messages=[
                {"role": "system", "content": "你是专业短视频剪辑导演，只输出严格 JSON。"},
                {"role": "user", "content": build_edit_plan_prompt(context)},
            ],
        )
        data = parse_json_object(content)
        plans = extract_plan_list(data)
        if not plans:
            raise ValueError("百炼返回的 plans 不是数组")
        for plan in plans:
            plan["ai_provider"] = "bailian"
            plan["ai_model"] = self.model
        return plans

    def test_connection(self) -> dict:
        content = self._chat_json(
            model=self.model,
            messages=[
                {"role": "system", "content": "只输出严格 JSON。"},
                {"role": "user", "content": "输出 {\"ok\":true,\"message\":\"pong\"}，不要添加其他内容。"},
            ],
            max_tokens=120,
        )
        data = parse_json_object(content)
        return {
            "ok": bool(data.get("ok")),
            "message": str(data.get("message") or "")[:120],
            "ai_provider": "bailian",
            "ai_model": self.model,
        }

    def _chat_json(self, model: str, messages: list[dict], max_tokens: int = 1000) -> str:
        try:
            response = self.client.chat.completions.create(
                model=model,
                messages=messages,
                response_format={"type": "json_object"},
                max_tokens=max_tokens,
            )
        except APITimeoutError:
            raise
        except Exception as exc:
            if _is_timeout_error(exc):
                raise
            response = self.client.chat.completions.create(model=model, messages=messages, max_tokens=max_tokens)
        return response.choices[0].message.content or "{}"

    def analyze_frames(self, frame_paths: list[str]) -> dict:
        content = [
            {
                "type": "text",
                "text": (
                    "你是短视频剪辑的视觉分析师。请分析这些关键帧，输出 JSON："
                    "{\"summary\":\"画面总结\",\"scenes\":[{\"frame\":1,\"description\":\"\",\"mood\":\"\",\"suggested_effect\":\"\"}],"
                    "\"recommended_tone\":\"festival/cinematic/anime/high_energy/clean_product/auto\"}"
                ),
            }
        ]
        for frame_path in frame_paths[:4]:
            content.append({"type": "image_url", "image_url": {"url": image_to_data_url(frame_path)}})
        try:
            response = self.client.chat.completions.create(
                model=self.vision_model,
                messages=[{"role": "user", "content": content}],
                response_format={"type": "json_object"},
                max_tokens=900,
            )
        except Exception:
            response = self.client.chat.completions.create(
                model=self.vision_model,
                messages=[{"role": "user", "content": content}],
                max_tokens=900,
            )
        result = parse_json_object(response.choices[0].message.content or "{}")
        result["ai_provider"] = "bailian"
        result["ai_model"] = self.vision_model
        return result


def _is_timeout_error(exc: Exception) -> bool:
    text = f"{exc.__class__.__name__} {exc}".lower()
    return "timeout" in text or "timed out" in text
