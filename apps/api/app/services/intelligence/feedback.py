from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.edit_plan import EditPlan
from app.models.feedback import Feedback


def project_feedback_signals(db: Session, project_id: str) -> dict:
    explicit = list(db.scalars(select(Feedback).where(Feedback.project_id == project_id)).all())
    if explicit:
        positive_actions = {"like", "use", "download", "favorite"}
        positive_styles: dict[str, int] = {}
        negative_styles: dict[str, int] = {}
        for item in explicit:
            style = item.visual_style or item.style_variant or "unknown"
            target = positive_styles if item.action in positive_actions else negative_styles
            target[style] = target.get(style, 0) + 1
        preferred = sorted(positive_styles.items(), key=lambda item: item[1], reverse=True)
        avoided = sorted(negative_styles.items(), key=lambda item: item[1], reverse=True)
        return {
            "history_count": len(explicit),
            "preferred_styles": [style for style, _ in preferred[:3]],
            "avoid_styles": [style for style, _ in avoided[:3]],
            "note": "已使用用户点赞、采用、下载或差评等显式反馈优化模板推荐。",
        }

    plans = list(db.scalars(select(EditPlan).where(EditPlan.project_id == project_id)).all())
    if not plans:
        return {
            "history_count": 0,
            "preferred_styles": [],
            "note": "当前项目暂无用户反馈，优先使用行业策略和爆款样本。",
        }

    style_counts: dict[str, int] = {}
    for edit_plan in plans:
        style = str(edit_plan.plan.get("visual_style") or edit_plan.plan.get("style_variant") or "unknown")
        style_counts[style] = style_counts.get(style, 0) + 1
    preferred = sorted(style_counts.items(), key=lambda item: item[1], reverse=True)
    return {
        "history_count": len(plans),
        "preferred_styles": [style for style, _ in preferred[:3]],
        "note": "已根据当前项目历史生成结果提取偏好，后续可接入下载、点赞、重生成、手动编辑等显式反馈。",
    }
