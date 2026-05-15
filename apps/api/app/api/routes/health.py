from fastapi import APIRouter

from app.core.config import get_settings

router = APIRouter(prefix="/health", tags=["health"])


@router.get("")
def health() -> dict:
    return {"status": "ok", "service": "clipspark-api"}


@router.get("/config")
def config_status() -> dict:
    settings = get_settings()
    providers = {
        "doubao": bool(settings.doubao_api_key),
        "openai": bool(settings.openai_api_key),
        "gemini": bool(settings.gemini_api_key),
        "openrouter_free": bool(settings.openrouter_api_key),
        "ollama": True,
        "bailian": bool(settings.dashscope_api_key),
    }
    return {
        "status": "ok",
        "default_ai_provider": settings.ai_provider,
        "providers": providers,
        "asr": {
            "openai_whisper": bool(settings.openai_api_key),
            "paraformer_public_callback": bool(settings.dashscope_api_key and settings.asr_public_base_url),
        },
        "asset_sources": {
            "pexels": bool(settings.pexels_api_key),
            "freesound": bool(settings.freesound_api_key),
        },
        "storage_driver": settings.storage_driver,
    }
