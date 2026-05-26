from pathlib import Path
from typing import Optional
from urllib.parse import unquote, urlparse

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.routes.generate import _attach_platform_exports
from app.db.session import get_db
from app.db.session import SessionLocal
from app.models.asset import Asset
from app.models.edit_plan import EditPlan
from app.models.render_job import RenderJob
from app.schemas.generate import EditPlanRead, EditPlanUpdate
from app.services.storage.local_storage import LocalStorage
from app.services.video.render_service import render_cover_image, render_preview_clip, render_text_video

router = APIRouter(prefix="/edit-plans", tags=["edit-plans"])


@router.patch("/{edit_plan_id}", response_model=EditPlanRead)
def update_edit_plan(edit_plan_id: str, payload: EditPlanUpdate, db: Session = Depends(get_db)) -> EditPlan:
    edit_plan = db.get(EditPlan, edit_plan_id)
    if not edit_plan:
        raise HTTPException(status_code=404, detail="Edit plan not found")

    plan = dict(edit_plan.plan)
    if payload.title is not None:
        plan["title"] = payload.title
        cover = plan.get("cover") if isinstance(plan.get("cover"), dict) else {}
        cover["title"] = payload.title
        plan["cover"] = cover
    if payload.cover_title is not None:
        cover = plan.get("cover") if isinstance(plan.get("cover"), dict) else {}
        cover["title"] = payload.cover_title
        plan["cover"] = cover
    if payload.hook is not None:
        plan["hook"] = payload.hook
    if payload.caption_lines is not None:
        plan["caption_lines"] = [line for line in payload.caption_lines if line.strip()]
    if payload.caption_segments is not None:
        caption_segments = _sanitize_caption_segments(payload.caption_segments)
        plan["caption_segments"] = caption_segments
        if caption_segments:
            plan["caption_lines"] = [segment["text"] for segment in caption_segments[:6]]
    if payload.visual_style is not None:
        plan["visual_style"] = payload.visual_style
    if payload.effect_style is not None:
        plan["effect_style"] = payload.effect_style
    if payload.bgm_style is not None:
        bgm = plan.get("bgm") if isinstance(plan.get("bgm"), dict) else {}
        bgm["style"] = payload.bgm_style
        plan["bgm"] = bgm
    if payload.bgm_volume is not None:
        bgm = plan.get("bgm") if isinstance(plan.get("bgm"), dict) else {}
        bgm["volume"] = max(0, min(payload.bgm_volume, 1))
        plan["bgm"] = bgm
    if payload.bgm_asset_id is not None:
        _assign_bgm_asset(plan, edit_plan.project_id, payload.bgm_asset_id, db)
    _attach_platform_exports(plan, edit_plan.target_platform)

    edit_plan.plan = plan
    edit_plan.status = "edited"
    db.commit()
    db.refresh(edit_plan)
    return edit_plan


@router.post("/{edit_plan_id}/render", response_model=EditPlanRead)
def rerender_edit_plan(edit_plan_id: str, request: Request, db: Session = Depends(get_db)) -> EditPlan:
    edit_plan = db.get(EditPlan, edit_plan_id)
    if not edit_plan:
        raise HTTPException(status_code=404, detail="Edit plan not found")
    asset = db.get(Asset, edit_plan.asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    plan = dict(edit_plan.plan)
    storage = LocalStorage()
    job = RenderJob(project_id=edit_plan.project_id, edit_plan_id=edit_plan.id, status="running", progress=10)
    db.add(job)
    db.flush()
    try:
        render_path = storage.new_render_path()
        job.progress = 35
        if asset.type == "text_idea":
            render_text_video(render_path, plan, edit_plan.aspect_ratio)
        else:
            render_preview_clip(
                asset.original_url,
                render_path,
                plan,
                edit_plan.aspect_ratio,
                _broll_paths_from_plan(plan, db),
                _audio_paths_from_plan(plan, db),
                _image_paths_from_plan(plan, db),
            )
        cover_path = storage.new_cover_path()
        job.progress = 80
        render_cover_image(render_path, cover_path, plan, edit_plan.aspect_ratio)
        plan["preview_url"] = storage.public_url_for_path(render_path, str(request.base_url))
        plan["cover_url"] = storage.public_url_for_path(cover_path, str(request.base_url))
        plan["preview_type"] = "rendered_clip"
        plan.pop("render_error", None)
        edit_plan.status = "planned"
        job.status = "succeeded"
        job.progress = 100
        job.output_video_url = plan["preview_url"]
        job.output_cover_url = plan["cover_url"]
        job.error_message = None
    except Exception as exc:
        plan["render_error"] = str(exc)
        edit_plan.status = "render_failed"
        job.status = "failed"
        job.progress = 100
        job.error_message = str(exc)

    edit_plan.plan = plan
    db.commit()
    db.refresh(edit_plan)
    return edit_plan


@router.get("/{edit_plan_id}/download")
def download_edit_plan_video(edit_plan_id: str, db: Session = Depends(get_db)) -> FileResponse:
    edit_plan = db.get(EditPlan, edit_plan_id)
    if not edit_plan:
        raise HTTPException(status_code=404, detail="Edit plan not found")
    plan = edit_plan.plan if isinstance(edit_plan.plan, dict) else {}
    path = _local_path_from_media_url(str(plan.get("preview_url") or ""))
    if not path or not path.exists():
        raise HTTPException(status_code=404, detail="Rendered video not found")
    filename = f"{str(plan.get('title') or 'clipspark-video')[:40]}.mp4"
    return FileResponse(path, media_type="video/mp4", filename=filename)


@router.get("/{edit_plan_id}/cover-download")
def download_edit_plan_cover(edit_plan_id: str, db: Session = Depends(get_db)) -> FileResponse:
    edit_plan = db.get(EditPlan, edit_plan_id)
    if not edit_plan:
        raise HTTPException(status_code=404, detail="Edit plan not found")
    plan = edit_plan.plan if isinstance(edit_plan.plan, dict) else {}
    path = _local_path_from_media_url(str(plan.get("cover_url") or ""))
    if not path or not path.exists():
        raise HTTPException(status_code=404, detail="Cover image not found")
    filename = f"{str(plan.get('title') or 'clipspark-cover')[:40]}.jpg"
    return FileResponse(path, media_type="image/jpeg", filename=filename)


@router.post("/{edit_plan_id}/cover-render", response_model=EditPlanRead)
def rerender_edit_plan_cover(edit_plan_id: str, request: Request, db: Session = Depends(get_db)) -> EditPlan:
    edit_plan = db.get(EditPlan, edit_plan_id)
    if not edit_plan:
        raise HTTPException(status_code=404, detail="Edit plan not found")
    plan = dict(edit_plan.plan)
    preview_path = _local_path_from_media_url(str(plan.get("preview_url") or ""))
    if not preview_path or not preview_path.exists():
        asset = db.get(Asset, edit_plan.asset_id)
        if not asset or not asset.original_url:
            raise HTTPException(status_code=404, detail="Preview video not found")
        preview_path = Path(asset.original_url)
    storage = LocalStorage()
    cover_path = storage.new_cover_path()
    try:
        render_cover_image(str(preview_path), cover_path, plan, edit_plan.aspect_ratio)
        plan["cover_url"] = storage.public_url_for_path(cover_path, str(request.base_url))
        plan.pop("render_error", None)
        edit_plan.status = "planned"
    except Exception as exc:
        plan["render_error"] = str(exc)
        edit_plan.status = "render_failed"
    edit_plan.plan = plan
    db.commit()
    db.refresh(edit_plan)
    return edit_plan


@router.post("/{edit_plan_id}/render-async")
def rerender_edit_plan_async(
    edit_plan_id: str,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> dict:
    edit_plan = db.get(EditPlan, edit_plan_id)
    if not edit_plan:
        raise HTTPException(status_code=404, detail="Edit plan not found")
    asset = db.get(Asset, edit_plan.asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    job = RenderJob(project_id=edit_plan.project_id, edit_plan_id=edit_plan.id, status="queued", progress=0)
    edit_plan.status = "render_queued"
    db.add(job)
    db.commit()
    db.refresh(job)
    background_tasks.add_task(_run_render_job, edit_plan.id, job.id, str(request.base_url))
    return {"job_id": job.id, "status": job.status, "progress": job.progress}


def _run_render_job(edit_plan_id: str, job_id: str, base_url: str) -> None:
    db = SessionLocal()
    try:
        edit_plan = db.get(EditPlan, edit_plan_id)
        job = db.get(RenderJob, job_id)
        if not edit_plan or not job:
            return
        asset = db.get(Asset, edit_plan.asset_id)
        if not asset:
            job.status = "failed"
            job.progress = 100
            job.error_message = "Asset not found"
            db.commit()
            return

        plan = dict(edit_plan.plan)
        storage = LocalStorage()
        try:
            job.status = "running"
            job.progress = 20
            db.commit()
            render_path = storage.new_render_path()
            if asset.type == "text_idea":
                render_text_video(render_path, plan, edit_plan.aspect_ratio)
            else:
                render_preview_clip(
                    asset.original_url,
                    render_path,
                    plan,
                    edit_plan.aspect_ratio,
                    _broll_paths_from_plan(plan, db),
                    _audio_paths_from_plan(plan, db),
                    _image_paths_from_plan(plan, db),
                )
            job.progress = 75
            db.commit()
            cover_path = storage.new_cover_path()
            render_cover_image(render_path, cover_path, plan, edit_plan.aspect_ratio)
            plan["preview_url"] = storage.public_url_for_path(render_path, base_url)
            plan["cover_url"] = storage.public_url_for_path(cover_path, base_url)
            plan["preview_type"] = "text_rendered_clip" if asset.type == "text_idea" else "rendered_clip"
            plan.pop("render_error", None)
            edit_plan.plan = plan
            edit_plan.status = "planned"
            job.status = "succeeded"
            job.progress = 100
            job.output_video_url = plan["preview_url"]
            job.output_cover_url = plan["cover_url"]
            job.error_message = None
        except Exception as exc:
            plan["render_error"] = str(exc)
            edit_plan.plan = plan
            edit_plan.status = "render_failed"
            job.status = "failed"
            job.progress = 100
            job.error_message = str(exc)
        db.commit()
    finally:
        db.close()


def _local_path_from_media_url(url: str) -> Optional[Path]:
    parsed = urlparse(url)
    marker = "/media/"
    if marker not in parsed.path:
        return None
    relative = unquote(parsed.path.split(marker, 1)[1])
    root = LocalStorage().root.resolve()
    target = (root / relative).resolve()
    if root not in target.parents and target != root:
        return None
    return target


def _sanitize_caption_segments(raw_segments: list[dict]) -> list[dict]:
    segments = []
    for raw in raw_segments[:24]:
        if not isinstance(raw, dict):
            continue
        text = str(raw.get("text") or "").strip()
        if not text:
            continue
        try:
            start = max(float(raw.get("start") or 0), 0)
            end = max(float(raw.get("end") or start + 2.2), start + 0.4)
        except (TypeError, ValueError):
            continue
        segments.append({"start": round(start, 2), "end": round(end, 2), "text": text[:42]})
    return sorted(segments, key=lambda item: item["start"])


def _assign_bgm_asset(plan: dict, project_id: str, asset_id: str, db: Session) -> None:
    if not asset_id:
        plan.pop("sfx_asset", None)
        bgm = plan.get("bgm") if isinstance(plan.get("bgm"), dict) else {}
        bgm.pop("external_audio", None)
        bgm.pop("external_audio_match_reason", None)
        plan["bgm"] = bgm
        return
    asset = db.get(Asset, asset_id)
    if not asset or asset.project_id != project_id:
        raise HTTPException(status_code=404, detail="BGM asset not found")
    if asset.type not in {"audio", "source_audio"} or not asset.original_url:
        raise HTTPException(status_code=400, detail="BGM asset must be an audio asset")
    metadata = asset.asset_metadata if isinstance(asset.asset_metadata, dict) else {}
    plan["sfx_asset"] = {
        "id": asset.id,
        "filename": asset.filename,
        "type": asset.type,
        "source": metadata.get("source"),
        "license": metadata.get("license"),
        "match_reason": "移动端指定 BGM",
    }
    bgm = plan.get("bgm") if isinstance(plan.get("bgm"), dict) else {}
    bgm["external_audio"] = asset.filename
    bgm["external_audio_match_reason"] = "移动端指定 BGM"
    plan["bgm"] = bgm


def _broll_paths_from_plan(plan: dict, db: Session) -> list[str]:
    broll = plan.get("broll_asset") if isinstance(plan.get("broll_asset"), dict) else {}
    asset_id = str(broll.get("id") or "")
    if not asset_id:
        return []
    asset = db.get(Asset, asset_id)
    if not asset or not asset.original_url:
        return []
    return [asset.original_url]


def _audio_paths_from_plan(plan: dict, db: Session) -> list[str]:
    sfx = plan.get("sfx_asset") if isinstance(plan.get("sfx_asset"), dict) else {}
    asset_id = str(sfx.get("id") or "")
    if not asset_id:
        return []
    asset = db.get(Asset, asset_id)
    if not asset or not asset.original_url:
        return []
    return [asset.original_url]


def _image_paths_from_plan(plan: dict, db: Session) -> list[str]:
    image = plan.get("image_asset") if isinstance(plan.get("image_asset"), dict) else {}
    asset_id = str(image.get("id") or "")
    if not asset_id:
        return []
    asset = db.get(Asset, asset_id)
    if not asset or not asset.original_url:
        return []
    return [asset.original_url]
