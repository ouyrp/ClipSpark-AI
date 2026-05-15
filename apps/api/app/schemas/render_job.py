from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class RenderJobRead(BaseModel):
    id: str
    project_id: str
    edit_plan_id: str
    status: str
    progress: int
    output_video_url: Optional[str]
    output_cover_url: Optional[str]
    error_message: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
