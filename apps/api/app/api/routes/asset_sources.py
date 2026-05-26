from pathlib import Path
from typing import Optional
from urllib.parse import urlencode
from urllib.request import Request as UrlRequest
from urllib.request import urlopen
import json

from fastapi import APIRouter, HTTPException, Query

from app.core.config import get_settings
from app.services.assets.source_registry import recommended_sources
from app.services.effects.library import template_presets

router = APIRouter(prefix="/asset-sources", tags=["asset-sources"])


@router.get("")
def list_asset_sources() -> list[dict]:
    return recommended_sources()


@router.get("/templates")
def list_template_presets() -> list[dict]:
    return template_presets()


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


@router.get("/local-music")
def list_local_music(
    q: str = Query("", description="按文件名/歌曲名搜索"),
    usable_only: bool = Query(False, description="只返回可直接渲染的普通音频"),
    limit: int = Query(24, ge=1, le=100),
) -> dict:
    root = get_settings().storage_root_path / "videos"
    if not root.exists():
        return {"source": "local_music", "status": "missing_directory", "items": [], "note": "storage/videos 目录不存在。"}
    files = [path for path in root.iterdir() if path.is_file()]
    lyric_stems = {path.stem for path in files if path.suffix.lower() == ".lrc"}
    items = []
    query = q.strip().lower()
    for path in sorted(files, key=lambda item: (item.suffix.lower() == ".ncm", item.name.lower())):
        suffix = path.suffix.lower()
        if suffix == ".lrc":
            continue
        item = _normalize_local_music(path, root, path.stem in lyric_stems)
        if not item:
            continue
        haystack = f"{item['name']} {item['filename']} {item['extension']}".lower()
        if query and query not in haystack:
            continue
        if usable_only and not item["usable"]:
            continue
        if item:
            items.append(item)
    total_count = len(items)
    limited_items = items[:limit]
    usable_count = sum(1 for item in items if item["usable"])
    encrypted_count = sum(1 for item in items if item["status"] == "unsupported_encrypted")
    return {
        "source": "local_music",
        "status": "succeeded",
        "items": limited_items,
        "summary": {
            "total_count": total_count,
            "usable_count": usable_count,
            "encrypted_count": encrypted_count,
            "lyrics_count": len(lyric_stems),
            "returned_count": len(limited_items),
            "query": q,
            "usable_only": usable_only,
        },
        "note": ".mp3/.m4a/.wav/.aac/.flac/.ogg 可直接作为 BGM；.ncm 是网易云加密格式，需先合法导出为普通音频。",
    }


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


def _normalize_local_music(path: Path, root: Path, has_lrc: bool) -> Optional[dict]:
    suffix = path.suffix.lower()
    supported = {".mp3", ".m4a", ".wav", ".aac", ".flac", ".ogg"}
    if suffix in supported:
        status = "usable"
        usable = True
        note = "可直接加入项目作为 BGM/音效素材。"
    elif suffix == ".ncm":
        status = "unsupported_encrypted"
        usable = False
        note = ".ncm 是网易云加密容器，不能直接渲染；请先通过合法方式导出为 mp3/m4a/wav。"
    else:
        return None
    relative = path.resolve().relative_to(root.resolve()).as_posix()
    return {
        "id": relative,
        "type": "audio",
        "name": path.stem,
        "filename": path.name,
        "extension": suffix.lstrip("."),
        "size_bytes": path.stat().st_size,
        "source": "local_music",
        "source_url": "",
        "download_url": "",
        "local_path": relative,
        "license": "Local file",
        "has_lrc": has_lrc,
        "usable": usable,
        "status": status,
        "note": note,
    }
