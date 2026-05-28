from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class PublishRecordCreate(BaseModel):
    platform: str
    status: str = "opened_app"
    title: Optional[str] = None
    caption: Optional[str] = None
    video_url: Optional[str] = None
    cover_url: Optional[str] = None
    metadata: Optional[dict] = None


class PublishRecordRead(BaseModel):
    id: str
    project_id: str
    edit_plan_id: str
    platform: str
    status: str
    title: Optional[str]
    caption: Optional[str]
    video_url: Optional[str]
    cover_url: Optional[str]
    publish_metadata: Optional[dict]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
