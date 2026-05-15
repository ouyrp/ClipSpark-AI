import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class Feedback(Base):
    __tablename__ = "feedback"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), nullable=False)
    edit_plan_id: Mapped[Optional[str]] = mapped_column(ForeignKey("edit_plans.id"))
    action: Mapped[str] = mapped_column(String(40), nullable=False)
    style_variant: Mapped[Optional[str]] = mapped_column(String(120))
    visual_style: Mapped[Optional[str]] = mapped_column(String(120))
    effect_style: Mapped[Optional[str]] = mapped_column(String(120))
    bgm_style: Mapped[Optional[str]] = mapped_column(String(120))
    note: Mapped[Optional[str]] = mapped_column(String(1000))
    feedback_metadata: Mapped[Optional[dict]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
