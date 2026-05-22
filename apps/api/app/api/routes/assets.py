from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.asset import Asset
from app.models.project import Project
from app.schemas.asset import AssetRead
from app.services.storage.local_storage import LocalStorage
from app.services.video.analysis import analyze_asset
from app.services.video.probe import probe_video

router = APIRouter(prefix="/projects/{project_id}/assets", tags=["assets"])


class AnalyzeAssetRequest(BaseModel):
    ai_provider: Optional[str] = None


class ImportSourceAssetRequest(BaseModel):
    download_url: str
    filename: Optional[str] = None
    source: str = "external"
    source_url: Optional[str] = None
    license: Optional[str] = None
    author: Optional[str] = None
    asset_type: str = "video"


class ImportLocalMusicRequest(BaseModel):
    local_path: str
    filename: Optional[str] = None


@router.post("", response_model=AssetRead)
def upload_asset(project_id: str, file: UploadFile = File(...), db: Session = Depends(get_db)) -> Asset:
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    asset_type = _asset_type_from_content_type(file.content_type or "")
    if asset_type not in {"video", "audio", "image"}:
        raise HTTPException(status_code=400, detail="Only video, audio and image uploads are supported")

    original_filename, saved_path = LocalStorage().save_upload(file)
    metadata = probe_video(saved_path) if asset_type in {"video", "audio"} else {}
    asset = Asset(
        project_id=project_id,
        type=asset_type,
        filename=original_filename,
        original_url=saved_path,
        duration_seconds=metadata.get("duration_seconds"),
        width=metadata.get("width"),
        height=metadata.get("height"),
        fps=metadata.get("fps"),
        asset_metadata=metadata.get("metadata"),
    )
    project.status = "uploaded"
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return asset


@router.post("/import-source", response_model=AssetRead)
def import_source_asset(project_id: str, payload: ImportSourceAssetRequest, db: Session = Depends(get_db)) -> Asset:
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    parsed = urlparse(payload.download_url)
    if parsed.scheme not in {"http", "https"}:
        raise HTTPException(status_code=400, detail="Only http/https source URLs are supported")

    suffix = Path(parsed.path).suffix or _suffix_for_asset_type(payload.asset_type)
    try:
        saved_name, saved_path = LocalStorage().save_remote_file(payload.download_url, suffix)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Import failed: {exc}") from exc

    metadata = probe_video(saved_path) if payload.asset_type == "video" else {}
    asset = Asset(
        project_id=project_id,
        type=f"source_{payload.asset_type}",
        filename=payload.filename or saved_name,
        original_url=saved_path,
        duration_seconds=metadata.get("duration_seconds"),
        width=metadata.get("width"),
        height=metadata.get("height"),
        fps=metadata.get("fps"),
        asset_metadata={
            "source": payload.source,
            "source_url": payload.source_url,
            "license": payload.license,
            "author": payload.author,
            "probe": metadata.get("metadata"),
        },
    )
    project.status = "uploaded"
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return asset


@router.post("/import-local-music", response_model=AssetRead)
def import_local_music(project_id: str, payload: ImportLocalMusicRequest, db: Session = Depends(get_db)) -> Asset:
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    root = (LocalStorage().root / "videos").resolve()
    target = (root / payload.local_path).resolve()
    if root not in target.parents or not target.exists() or not target.is_file():
        raise HTTPException(status_code=400, detail="Invalid local music path")
    if target.suffix.lower() not in {".mp3", ".m4a", ".wav", ".aac", ".flac", ".ogg"}:
        raise HTTPException(status_code=400, detail="Only plain audio files can be imported. NCM must be legally converted first.")

    metadata = probe_video(str(target))
    lyric_path = target.with_suffix(".lrc")
    asset = Asset(
        project_id=project_id,
        type="source_audio",
        filename=payload.filename or target.name,
        original_url=str(target),
        duration_seconds=metadata.get("duration_seconds"),
        width=None,
        height=None,
        fps=None,
        asset_metadata={
            "source": "local_music",
            "source_url": "",
            "license": "Local file",
            "author": None,
            "lyrics_path": str(lyric_path) if lyric_path.exists() else None,
            "probe": metadata.get("metadata"),
        },
    )
    project.status = "uploaded"
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return asset


def _suffix_for_asset_type(asset_type: str) -> str:
    if asset_type == "audio":
        return ".mp3"
    if asset_type == "image":
        return ".jpg"
    return ".mp4"


def _asset_type_from_content_type(content_type: str) -> str:
    if content_type.startswith("video/"):
        return "video"
    if content_type.startswith("audio/"):
        return "audio"
    if content_type.startswith("image/"):
        return "image"
    return "file"


@router.get("", response_model=list[AssetRead])
def list_assets(project_id: str, db: Session = Depends(get_db)) -> list[Asset]:
    return list(db.scalars(select(Asset).where(Asset.project_id == project_id).order_by(Asset.created_at.desc())).all())


@router.delete("/{asset_id}")
def delete_asset(project_id: str, asset_id: str, db: Session = Depends(get_db)) -> dict:
    asset = db.get(Asset, asset_id)
    if not asset or asset.project_id != project_id:
        raise HTTPException(status_code=404, detail="Asset not found")
    db.delete(asset)
    db.commit()
    return {"status": "deleted", "asset_id": asset_id}


@router.post("/{asset_id}/analyze")
def analyze_uploaded_asset(
    project_id: str,
    asset_id: str,
    payload: AnalyzeAssetRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> dict:
    asset = db.get(Asset, asset_id)
    if not asset or asset.project_id != project_id:
        raise HTTPException(status_code=404, detail="Asset not found")
    analysis = analyze_asset(asset.original_url, asset.duration_seconds, str(request.base_url), payload.ai_provider)
    return {
        "asset_id": asset.id,
        "filename": asset.filename,
        "duration_seconds": asset.duration_seconds,
        "width": asset.width,
        "height": asset.height,
        "fps": asset.fps,
        "analysis": analysis,
    }
