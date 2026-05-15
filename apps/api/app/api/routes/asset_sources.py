from urllib.parse import urlencode
from urllib.request import Request as UrlRequest
from urllib.request import urlopen
import json

from fastapi import APIRouter, HTTPException, Query

from app.core.config import get_settings
from app.services.assets.source_registry import recommended_sources

router = APIRouter(prefix="/asset-sources", tags=["asset-sources"])


@router.get("")
def list_asset_sources() -> list[dict]:
    return recommended_sources()


@router.get("/search")
def search_asset_sources(
    q: str = Query("short video background", min_length=1),
    source: str = Query("pexels"),
    kind: str = Query("videos"),
) -> dict:
    if source == "freesound":
        return _search_freesound(q)
    if source != "pexels":
        raise HTTPException(status_code=400, detail="当前支持 Pexels 和 Freesound 搜索。")
    return _search_pexels(q, kind)


def _search_pexels(query: str, kind: str) -> dict:
    settings = get_settings()
    if not settings.pexels_api_key:
        return {
            "source": "pexels",
            "status": "missing_api_key",
            "items": [],
            "note": "配置 PEXELS_API_KEY 后可搜索可商用 B-roll 视频/图片。",
        }
    endpoint = "https://api.pexels.com/videos/search" if kind == "videos" else "https://api.pexels.com/v1/search"
    params = urlencode({"query": query, "per_page": 8, "orientation": "portrait"})
    request = UrlRequest(f"{endpoint}?{params}", headers={"Authorization": settings.pexels_api_key})
    try:
        with urlopen(request, timeout=12) as response:
            data = json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        return {"source": "pexels", "status": "failed", "items": [], "error": str(exc)}

    if kind == "videos":
        items = [_normalize_pexels_video(item) for item in data.get("videos", [])]
    else:
        items = [_normalize_pexels_photo(item) for item in data.get("photos", [])]
    return {"source": "pexels", "status": "succeeded", "items": items}


def _normalize_pexels_video(item: dict) -> dict:
    files = item.get("video_files") or []
    best = next((file for file in files if file.get("quality") == "hd"), files[0] if files else {})
    return {
        "id": str(item.get("id") or ""),
        "type": "video",
        "preview_url": item.get("image"),
        "download_url": best.get("link"),
        "width": item.get("width"),
        "height": item.get("height"),
        "duration": item.get("duration"),
        "author": (item.get("user") or {}).get("name"),
        "source_url": item.get("url"),
        "license": "Pexels License",
        "commercial_allowed": True,
        "attribution_required": False,
    }


def _normalize_pexels_photo(item: dict) -> dict:
    src = item.get("src") or {}
    return {
        "id": str(item.get("id") or ""),
        "type": "image",
        "preview_url": src.get("medium"),
        "download_url": src.get("large2x") or src.get("original"),
        "width": item.get("width"),
        "height": item.get("height"),
        "author": item.get("photographer"),
        "source_url": item.get("url"),
        "license": "Pexels License",
        "commercial_allowed": True,
        "attribution_required": False,
    }


def _search_freesound(query: str) -> dict:
    settings = get_settings()
    if not settings.freesound_api_key:
        return {
            "source": "freesound",
            "status": "missing_api_key",
            "items": [],
            "note": "配置 FREESOUND_API_KEY 后可搜索 CC0/CC BY 音效；系统会过滤 CC BY-NC。",
        }
    params = urlencode(
        {
            "query": query,
            "filter": "license:(\"Creative Commons 0\" OR \"Attribution\")",
            "fields": "id,name,url,username,license,previews,download,duration",
            "page_size": 8,
        }
    )
    request = UrlRequest(
        f"https://freesound.org/apiv2/search/text/?{params}",
        headers={"Authorization": f"Token {settings.freesound_api_key}"},
    )
    try:
        with urlopen(request, timeout=12) as response:
            data = json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        return {"source": "freesound", "status": "failed", "items": [], "error": str(exc)}
    return {
        "source": "freesound",
        "status": "succeeded",
        "items": [_normalize_freesound(item) for item in data.get("results", [])],
    }


def _normalize_freesound(item: dict) -> dict:
    previews = item.get("previews") or {}
    license_name = str(item.get("license") or "")
    return {
        "id": str(item.get("id") or ""),
        "type": "audio",
        "preview_url": previews.get("preview-hq-mp3") or previews.get("preview-lq-mp3"),
        "download_url": previews.get("preview-hq-mp3") or previews.get("preview-lq-mp3"),
        "duration": item.get("duration"),
        "author": item.get("username"),
        "source_url": item.get("url"),
        "name": item.get("name"),
        "license": license_name,
        "commercial_allowed": "NonCommercial" not in license_name,
        "attribution_required": "Attribution" in license_name,
    }
