from typing import Optional
import subprocess
import uuid

from fastapi import APIRouter, Query
import imageio_ffmpeg

from app.core.config import get_settings
from app.services.ai.free_provider import build_free_provider
from app.services.storage.local_storage import LocalStorage
from app.services.video.asr import transcribe_audio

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
            "local_faster_whisper": _module_available("faster_whisper"),
        },
        "asset_sources": {
            "pexels": bool(settings.pexels_api_key),
            "freesound": bool(settings.freesound_api_key),
        },
        "storage_driver": settings.storage_driver,
    }


@router.get("/ai-test")
def ai_test(provider: Optional[str] = Query(None)) -> dict:
    selected = provider or get_settings().ai_provider
    try:
        result = build_free_provider(selected).test_connection()
    except Exception as exc:
        return {
            "status": "failed",
            "ai_provider": selected,
            "error": str(exc),
            "note": "这说明当前不是模型真实成功返回，生成时会进入本地兜底或提示错误。",
        }
    return {
        "status": "succeeded" if result.get("ok") else "unexpected_response",
        **result,
        "note": "模型已完成一次真实文本调用。视觉理解仍需在素材分析时单独调用视觉模型验证。",
    }


@router.get("/vision-test")
def vision_test(provider: Optional[str] = Query(None)) -> dict:
    selected = provider or get_settings().ai_provider
    storage = LocalStorage()
    frame_path = storage.root / "processed" / f"vision-test-{uuid.uuid4()}.jpg"
    frame_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        _create_vision_test_frame(str(frame_path))
        result = build_free_provider(selected).analyze_frames([str(frame_path)])
    except Exception as exc:
        return {
            "status": "failed",
            "ai_provider": selected,
            "error": str(exc),
            "note": "视觉模型没有完成真实图片理解调用。素材分析时会进入本地关键帧兜底。",
        }
    return {
        "status": "succeeded",
        "ai_provider": result.get("ai_provider", selected),
        "ai_model": result.get("ai_model"),
        "summary": result.get("summary"),
        "recommended_tone": result.get("recommended_tone"),
        "note": "视觉模型已完成一次真实图片理解调用。",
    }


@router.get("/asr-test")
def asr_test() -> dict:
    storage = LocalStorage()
    audio_path = storage.root / "processed" / f"asr-test-{uuid.uuid4()}.m4a"
    audio_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        _create_asr_test_audio(str(audio_path))
        result = transcribe_audio(str(audio_path), "http://localhost:8000/")
    except Exception as exc:
        return {
            "status": "failed",
            "error": str(exc),
            "note": "ASR 自检音频创建或识别链路失败。",
        }
    return {
        "status": "succeeded" if result.get("status") == "succeeded" else result.get("status", "unknown"),
        "provider": result.get("provider"),
        "model": result.get("model"),
        "text": result.get("text"),
        "segments": len(result.get("segments") or []),
        "audio_info": result.get("audio_info"),
        "note": result.get("note") or ("ASR 已完成真实识别。" if result.get("status") == "succeeded" else "音频链路可用，真实 ASR 尚未配置。"),
        "error": result.get("error"),
    }


def _create_vision_test_frame(output_path: str) -> None:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    command = [
        ffmpeg,
        "-y",
        "-f",
        "lavfi",
        "-i",
        "color=c=0xdbeafe:s=640x360",
        "-frames:v",
        "1",
        "-vf",
        (
            "drawbox=x=56:y=54:w=220:h=96:color=0xffd166@0.95:t=fill,"
            "drawbox=x=330:y=82:w=190:h=150:color=0x1677ff@0.82:t=fill,"
            "drawbox=x=96:y=220:w=420:h=42:color=0x0f172a@0.72:t=fill"
        ),
        output_path,
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr[-600:] or "Failed to create vision test frame")


def _create_asr_test_audio(output_path: str) -> None:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    command = [
        ffmpeg,
        "-y",
        "-f",
        "lavfi",
        "-i",
        "sine=frequency=880:sample_rate=16000:duration=2",
        "-ac",
        "1",
        "-c:a",
        "aac",
        output_path,
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr[-600:] or "Failed to create ASR test audio")


def _module_available(name: str) -> bool:
    try:
        __import__(name)
        return True
    except Exception:
        return False
