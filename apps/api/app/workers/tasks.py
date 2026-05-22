from typing import Optional

from app.api.routes.edit_plans import _audio_paths_from_plan, _broll_paths_from_plan, _image_paths_from_plan
from app.db.session import SessionLocal
from app.models.asset import Asset
from app.models.edit_plan import EditPlan
from app.models.render_job import RenderJob
from app.services.storage.local_storage import LocalStorage
from app.services.video.render_service import render_cover_image, render_preview_clip, render_text_video
from app.workers.celery_app import celery_app


@celery_app.task(name="app.workers.tasks.render_video")
def render_video(edit_plan_id: str, job_id: Optional[str] = None, base_url: str = "http://localhost:8000/") -> dict:
    db = SessionLocal()
    try:
        edit_plan = db.get(EditPlan, edit_plan_id)
        if not edit_plan:
            return {"edit_plan_id": edit_plan_id, "status": "failed", "error": "Edit plan not found"}

        job = db.get(RenderJob, job_id) if job_id else None
        if not job:
            job = RenderJob(project_id=edit_plan.project_id, edit_plan_id=edit_plan.id, status="queued", progress=0)
            db.add(job)
            db.flush()

        asset = db.get(Asset, edit_plan.asset_id)
        if not asset:
            job.status = "failed"
            job.progress = 100
            job.error_message = "Asset not found"
            edit_plan.status = "render_failed"
            db.commit()
            return {"edit_plan_id": edit_plan.id, "job_id": job.id, "status": "failed", "error": job.error_message}

        plan = dict(edit_plan.plan)
        storage = LocalStorage()
        try:
            job.status = "running"
            job.progress = 20
            edit_plan.status = "render_running"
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
        return {
            "edit_plan_id": edit_plan.id,
            "job_id": job.id,
            "status": job.status,
            "progress": job.progress,
            "output_video_url": job.output_video_url,
            "output_cover_url": job.output_cover_url,
            "error": job.error_message,
        }
    finally:
        db.close()
