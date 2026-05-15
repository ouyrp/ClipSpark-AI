from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.render_job import RenderJob
from app.schemas.render_job import RenderJobRead

router = APIRouter(prefix="/render-jobs", tags=["render-jobs"])


@router.get("", response_model=list[RenderJobRead])
def list_render_jobs(
    project_id: Optional[str] = None,
    edit_plan_id: Optional[str] = None,
    db: Session = Depends(get_db),
) -> list[RenderJob]:
    query = select(RenderJob).order_by(RenderJob.created_at.desc())
    if project_id:
        query = query.where(RenderJob.project_id == project_id)
    if edit_plan_id:
        query = query.where(RenderJob.edit_plan_id == edit_plan_id)
    return list(db.scalars(query).all())


@router.get("/{render_job_id}", response_model=RenderJobRead)
def get_render_job(render_job_id: str, db: Session = Depends(get_db)) -> RenderJob:
    job = db.get(RenderJob, render_job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Render job not found")
    return job
