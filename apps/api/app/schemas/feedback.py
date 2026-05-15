from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class FeedbackCreate(BaseModel):
    action: str
    note: Optional[str] = None


class FeedbackRead(BaseModel):
    id: str
    project_id: str
    edit_plan_id: Optional[str]
    action: str
    style_variant: Optional[str]
    visual_style: Optional[str]
    effect_style: Optional[str]
    bgm_style: Optional[str]
    note: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}
