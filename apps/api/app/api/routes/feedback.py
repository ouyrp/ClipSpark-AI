from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.edit_plan import EditPlan
from app.models.feedback import Feedback
from app.models.project import Project
from app.schemas.feedback import FeedbackCreate, FeedbackRead

router = APIRouter(prefix="/feedback", tags=["feedback"])


@router.post("/edit-plans/{edit_plan_id}", response_model=FeedbackRead)
def create_edit_plan_feedback(edit_plan_id: str, payload: FeedbackCreate, db: Session = Depends(get_db)) -> Feedback:
    edit_plan = db.get(EditPlan, edit_plan_id)
    if not edit_plan:
        raise HTTPException(status_code=404, detail="Edit plan not found")
    plan = edit_plan.plan if isinstance(edit_plan.plan, dict) else {}
    bgm = plan.get("bgm") if isinstance(plan.get("bgm"), dict) else {}
    feedback = Feedback(
        project_id=edit_plan.project_id,
        edit_plan_id=edit_plan.id,
        action=payload.action,
        style_variant=str(plan.get("style_variant") or "") or None,
        visual_style=str(plan.get("visual_style") or "") or None,
        effect_style=str(plan.get("effect_style") or "") or None,
        bgm_style=str(bgm.get("style") or "") or None,
        note=payload.note,
        feedback_metadata={"title": plan.get("title"), "preview_type": plan.get("preview_type")},
    )
    db.add(feedback)
    db.commit()
    db.refresh(feedback)
    return feedback


@router.get("/projects/{project_id}", response_model=list[FeedbackRead])
def list_project_feedback(project_id: str, db: Session = Depends(get_db)) -> list[Feedback]:
    if not db.get(Project, project_id):
        raise HTTPException(status_code=404, detail="Project not found")
    return list(
        db.scalars(
            select(Feedback).where(Feedback.project_id == project_id).order_by(Feedback.created_at.desc())
        ).all()
    )
