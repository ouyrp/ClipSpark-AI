from pathlib import Path

from openai import OpenAI

from app.core.config import get_settings
from app.services.storage.local_storage import LocalStorage


def transcribe_audio(audio_path: str, public_base_url: str) -> dict:
    if not audio_path:
        return {"status": "no_audio", "text": "", "segments": []}

    settings = get_settings()
    if settings.openai_api_key:
        result = _transcribe_with_openai(audio_path)
        if result.get("status") == "succeeded":
            return result

    if settings.asr_public_base_url:
        public_url = LocalStorage().public_url_for_path(audio_path, settings.asr_public_base_url or public_base_url)
        return {
            "status": "ready_for_paraformer",
            "file_url": public_url,
            "text": "",
            "segments": [],
            "note": "音频已准备好，可接入百炼 Paraformer 异步识别任务。",
        }

    return {
        "status": "asr_unconfigured",
        "text": "",
        "segments": [],
        "note": "未配置 OPENAI_API_KEY 或 ASR_PUBLIC_BASE_URL，暂不能执行真实 ASR。",
    }


def _transcribe_with_openai(audio_path: str) -> dict:
    settings = get_settings()
    target = Path(audio_path)
    if not target.exists():
        return {"status": "missing_audio", "text": "", "segments": []}
    try:
        client = OpenAI(api_key=settings.openai_api_key, base_url=settings.openai_base_url)
        with target.open("rb") as audio_file:
            transcription = client.audio.transcriptions.create(
                model=settings.openai_asr_model,
                file=audio_file,
                response_format="verbose_json",
                timestamp_granularities=["segment"],
            )
        data = transcription.model_dump() if hasattr(transcription, "model_dump") else dict(transcription)
        segments = [
            {
                "start": float(segment.get("start") or 0),
                "end": float(segment.get("end") or 0),
                "text": str(segment.get("text") or "").strip(),
            }
            for segment in data.get("segments", [])
            if str(segment.get("text") or "").strip()
        ]
        return {
            "status": "succeeded",
            "provider": "openai",
            "model": settings.openai_asr_model,
            "text": str(data.get("text") or "").strip(),
            "segments": segments,
        }
    except Exception as exc:
        return {
            "status": "failed",
            "provider": "openai",
            "model": settings.openai_asr_model,
            "text": "",
            "segments": [],
            "error": str(exc),
        }
