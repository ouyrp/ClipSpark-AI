from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.models.edit_plan import EditPlan
from app.models.project import Project
from app.models.publish_record import PublishRecord
from app.schemas.publish import PublishRecordCreate, PublishRecordRead

router = APIRouter(prefix="/publish", tags=["publish"])

PlatformId = Literal["douyin", "xiaohongshu", "bilibili"]


class PublishPlatformRead(BaseModel):
    id: PlatformId
    name: str
    mode: str
    direct_publish_ready: bool
    app_package: str
    required_credentials: list[str]
    notes: str


class PublishPackageRead(BaseModel):
    edit_plan_id: str
    platform: PlatformId
    mode: str
    direct_publish_ready: bool
    title: str
    caption: str
    tags: list[str]
    video_url: str
    cover_url: str
    app_package: str
    next_action: str


@router.get("/platforms", response_model=list[PublishPlatformRead])
def list_publish_platforms() -> list[PublishPlatformRead]:
    return [_platform_status(platform) for platform in ("douyin", "xiaohongshu", "bilibili")]


@router.get("/edit-plans/{edit_plan_id}/{platform}", response_model=PublishPackageRead)
def publish_package(edit_plan_id: str, platform: PlatformId, db: Session = Depends(get_db)) -> PublishPackageRead:
    edit_plan = db.get(EditPlan, edit_plan_id)
    if not edit_plan:
        raise HTTPException(status_code=404, detail="Edit plan not found")

    plan = edit_plan.plan or {}
    exports = plan.get("platform_exports") if isinstance(plan.get("platform_exports"), dict) else {}
    platform_copy = exports.get(platform) if isinstance(exports.get(platform), dict) else plan.get("publish_copy", {})
    if not isinstance(platform_copy, dict):
        platform_copy = {}

    status = _platform_status(platform)
    return PublishPackageRead(
        edit_plan_id=edit_plan_id,
        platform=platform,
        mode=status.mode,
        direct_publish_ready=status.direct_publish_ready,
        title=str(platform_copy.get("title") or plan.get("title") or "ClipSpark AI 成片"),
        caption=str(platform_copy.get("caption") or ""),
        tags=[str(tag).replace("#", "") for tag in platform_copy.get("tags", []) if str(tag).strip()]
        if isinstance(platform_copy.get("tags"), list)
        else [],
        video_url=str(plan.get("preview_url") or ""),
        cover_url=str(plan.get("cover_url") or ""),
        app_package=status.app_package,
        next_action="open_app_share" if not status.direct_publish_ready else "oauth_publish_flow",
    )


@router.post("/edit-plans/{edit_plan_id}/records", response_model=PublishRecordRead)
def create_publish_record(edit_plan_id: str, payload: PublishRecordCreate, db: Session = Depends(get_db)) -> PublishRecord:
    edit_plan = db.get(EditPlan, edit_plan_id)
    if not edit_plan:
        raise HTTPException(status_code=404, detail="Edit plan not found")
    plan = edit_plan.plan if isinstance(edit_plan.plan, dict) else {}
    record = PublishRecord(
        project_id=edit_plan.project_id,
        edit_plan_id=edit_plan.id,
        platform=payload.platform,
        status=payload.status,
        title=payload.title or str(plan.get("title") or ""),
        caption=payload.caption,
        video_url=payload.video_url or str(plan.get("preview_url") or ""),
        cover_url=payload.cover_url or str(plan.get("cover_url") or ""),
        publish_metadata=payload.metadata,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.get("/edit-plans/{edit_plan_id}/records", response_model=list[PublishRecordRead])
def list_edit_plan_publish_records(edit_plan_id: str, db: Session = Depends(get_db)) -> list[PublishRecord]:
    if not db.get(EditPlan, edit_plan_id):
        raise HTTPException(status_code=404, detail="Edit plan not found")
    return list(
        db.scalars(
            select(PublishRecord).where(PublishRecord.edit_plan_id == edit_plan_id).order_by(PublishRecord.created_at.desc())
        ).all()
    )


@router.get("/projects/{project_id}/records", response_model=list[PublishRecordRead])
def list_project_publish_records(project_id: str, db: Session = Depends(get_db)) -> list[PublishRecord]:
    if not db.get(Project, project_id):
        raise HTTPException(status_code=404, detail="Project not found")
    return list(
        db.scalars(
            select(PublishRecord).where(PublishRecord.project_id == project_id).order_by(PublishRecord.created_at.desc())
        ).all()
    )


def _platform_status(platform: PlatformId) -> PublishPlatformRead:
    settings = get_settings()
    configs = {
        "douyin": {
            "name": "抖音",
            "app_package": "com.ss.android.ugc.aweme",
            "ready": bool(settings.douyin_client_key and settings.douyin_client_secret),
            "required": ["DOUYIN_CLIENT_KEY", "DOUYIN_CLIENT_SECRET"],
            "notes": "开放平台直发需要应用审核、用户 OAuth 授权和视频发布能力；未配置时使用 Android App 分享发布。",
        },
        "xiaohongshu": {
            "name": "小红书",
            "app_package": "com.xingin.xhs",
            "ready": bool(settings.xiaohongshu_client_id and settings.xiaohongshu_client_secret),
            "required": ["XIAOHONGSHU_CLIENT_ID", "XIAOHONGSHU_CLIENT_SECRET"],
            "notes": "小红书内容发布能力依赖账号资质和开放能力；未配置时使用 Android App 分享发布。",
        },
        "bilibili": {
            "name": "B 站",
            "app_package": "tv.danmaku.bili",
            "ready": bool(settings.bilibili_client_id and settings.bilibili_client_secret),
            "required": ["BILIBILI_CLIENT_ID", "BILIBILI_CLIENT_SECRET"],
            "notes": "开放平台直发需要账号授权、投稿能力和分片上传流程；未配置时使用 Android App 分享发布。",
        },
    }
    item = configs[platform]
    return PublishPlatformRead(
        id=platform,
        name=item["name"],
        mode="direct_api" if item["ready"] else "app_share",
        direct_publish_ready=item["ready"],
        app_package=item["app_package"],
        required_credentials=item["required"],
        notes=item["notes"],
    )
