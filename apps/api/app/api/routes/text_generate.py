import uuid

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.routes.generate import _apply_template_to_plan, _attach_platform_exports, _prepare_plan_variant, _style_variants_for_asset, _template_goal, _template_summary
from app.db.session import get_db
from app.models.asset import Asset
from app.models.edit_plan import EditPlan
from app.models.project import Project
from app.models.render_job import RenderJob
from app.schemas.generate import EditPlanRead, TextGenerateRequest
from app.services.ai.fallback import fallback_edit_plans
from app.services.ai.free_provider import build_free_provider
from app.services.effects.library import template_by_id, template_effect_options
from app.services.intelligence.strategy import build_intelligence_context
from app.services.storage.local_storage import LocalStorage
from app.services.video.render_service import render_cover_image, render_text_video

router = APIRouter(prefix="/text-generate", tags=["text-generate"])


@router.post("", response_model=list[EditPlanRead])
def generate_from_text(payload: TextGenerateRequest, request: Request, db: Session = Depends(get_db)) -> list[EditPlan]:
    idea = payload.idea.strip()
    if not idea:
        return []

    storage = LocalStorage()
    idea_path = storage.uploads / f"{uuid.uuid4()}.txt"
    idea_path.write_text(idea, encoding="utf-8")

    project = Project(name=payload.project_name.strip() or _project_name_from_idea(idea))
    db.add(project)
    db.flush()

    asset = Asset(
        project_id=project.id,
        type="text_idea",
        filename="文字想法.txt",
        original_url=str(idea_path),
        duration_seconds=30,
        width=1080,
        height=1920,
        fps=30,
        asset_metadata={"idea": idea},
    )
    db.add(asset)
    db.flush()

    template = template_by_id(payload.template_id)
    creative_tone = str((template or {}).get("tone") or payload.creative_tone or "auto")
    user_goal = _template_goal(idea, template) or idea
    asset_analysis = {
        "summary": f"文字想法：{idea}",
        "vision": {"status": "text_only", "message": "本次没有上传视频素材，AI 会根据文字生成脚本、字幕、特效和 BGM。"},
        "audio": {"status": "generated_bgm", "message": "无原始背景音，使用自动生成 BGM。"},
        "frames": [],
    }
    context = {
        "project_id": project.id,
        "project_name": project.name,
        "asset_id": asset.id,
        "filename": asset.filename,
        "duration_seconds": asset.duration_seconds,
        "width": asset.width,
        "height": asset.height,
        "fps": asset.fps,
        "target_platform": payload.target_platform,
        "aspect_ratio": payload.aspect_ratio,
        "version_count": payload.version_count,
        "user_goal": user_goal,
        "creative_tone": creative_tone,
        "template_id": payload.template_id,
        "template": _template_summary(template),
        "ai_provider": payload.ai_provider,
        "effect_options": template_effect_options(template, creative_tone),
        "asset_analysis": asset_analysis,
        "text_to_video": True,
    }
    style_variants = _style_variants_for_asset(creative_tone, context)
    context["style_variants"] = style_variants
    context["strategy_intelligence"] = build_intelligence_context(context, db)

    ai_trace = {
        "mode": "model",
        "provider": payload.ai_provider or "default",
        "model": None,
        "status": "succeeded",
        "error": None,
    }
    try:
        provider = build_free_provider(payload.ai_provider)
        ai_trace["provider"] = provider.provider_id if hasattr(provider, "provider_id") else provider.__class__.__name__
        ai_trace["model"] = getattr(provider, "text_model", getattr(provider, "model", None))
        plans = provider.generate_edit_plans(context)
    except Exception as exc:
        ai_trace = {
            "mode": "fallback",
            "provider": payload.ai_provider or "default",
            "model": None,
            "status": "failed",
            "error": str(exc),
        }
        plans = fallback_edit_plans({**context, "ai_error": str(exc)})
    if len(plans) < payload.version_count:
        fallback_plans = fallback_edit_plans({**context, "ai_error": "AI 返回方案数量不足，已自动补齐。"})
        for item in fallback_plans:
            item["ai_trace"] = {
                "mode": "fallback",
                "provider": ai_trace["provider"],
                "model": ai_trace["model"],
                "status": "partial_fallback",
                "error": "AI 返回方案数量不足，已自动补齐。",
            }
        plans = plans + fallback_plans[len(plans) : payload.version_count]

    edit_plans: list[EditPlan] = []
    for index, plan in enumerate(plans[: payload.version_count]):
        plan.setdefault("ai_trace", ai_trace)
        _prepare_plan_variant(plan, index, asset.duration_seconds, creative_tone, asset_analysis, style_variants)
        _apply_template_to_plan(plan, template, index)
        _prepare_text_plan(plan, idea, index)
        _attach_platform_exports(plan, payload.target_platform)
        job = RenderJob(project_id=project.id, edit_plan_id="", status="running", progress=10)
        try:
            render_path = storage.new_render_path()
            job.progress = 35
            render_text_video(render_path, plan, payload.aspect_ratio)
            cover_path = storage.new_cover_path()
            job.progress = 80
            render_cover_image(render_path, cover_path, plan, payload.aspect_ratio)
            plan["preview_url"] = storage.public_url_for_path(render_path, str(request.base_url))
            plan["cover_url"] = storage.public_url_for_path(cover_path, str(request.base_url))
            plan["preview_type"] = "text_rendered_clip"
            plan["render_features"] = [
                "text_to_video",
                "ai_script",
                "title_overlay",
                "subtitle_overlay",
                "style_effect",
                "auto_bgm_mix",
                "source_audio_muted",
            ]
            job.status = "succeeded"
            job.progress = 100
            job.output_video_url = plan["preview_url"]
            job.output_cover_url = plan["cover_url"]
        except Exception as exc:
            plan["preview_type"] = "render_failed"
            plan["render_error"] = str(exc)
            job.status = "failed"
            job.progress = 100
            job.error_message = str(exc)

        edit_plan = EditPlan(
            project_id=project.id,
            asset_id=asset.id,
            target_platform=payload.target_platform,
            aspect_ratio=payload.aspect_ratio,
            duration_seconds=plan.get("duration"),
            plan=plan,
            status="planned" if job.status == "succeeded" else "render_failed",
        )
        db.add(edit_plan)
        db.flush()
        job.edit_plan_id = edit_plan.id
        db.add(job)
        edit_plans.append(edit_plan)

    project.status = "planned"
    db.commit()
    for edit_plan in edit_plans:
        db.refresh(edit_plan)
    return edit_plans


def _prepare_text_plan(plan: dict, idea: str, index: int) -> None:
    plan["duration"] = max(18, min(float(plan.get("duration") or 28), 35))
    plan["source_audio_muted"] = True
    plan["analysis_summary"] = "AI 已根据文字想法生成脚本、标题、字幕、特效和背景音乐。"
    plan["strategy_note"] = (
        f"{plan.get('strategy_note', '')} "
        "这是文字直出视频：无需上传素材，当前版本以动态图文、字幕包装、风格特效和自动 BGM 生成可预览短片。"
    ).strip()
    style_titles = ["烟花高光版", "动漫像素热血版", "季节情绪氛围版"]
    idea_lines = _idea_lines(idea)
    template_name = str(plan.get("template_name") or "").strip()
    plan["title"] = f"{idea_lines[0]} · {template_name or style_titles[index % len(style_titles)]}"
    plan["hook"] = idea[:34]
    effect_line = _text_template_effect_line(plan, index)
    plan["caption_lines"] = [
        idea_lines[0],
        idea_lines[1] if len(idea_lines) > 1 else "AI 自动生成可发布短视频",
        effect_line,
    ]
    publish_copy = plan.get("publish_copy") if isinstance(plan.get("publish_copy"), dict) else {}
    publish_copy["caption"] = f"{idea[:48]} #AI短视频 #一键成片"
    plan["publish_copy"] = publish_copy


def _text_template_effect_line(plan: dict, index: int) -> str:
    bundle = plan.get("template_effect_bundle") if isinstance(plan.get("template_effect_bundle"), list) else []
    text = " ".join(str(item) for item in bundle + [plan.get("visual_style"), plan.get("effect_style"), (plan.get("bgm") or {}).get("style") if isinstance(plan.get("bgm"), dict) else ""])
    if any(token in text for token in ["fireworks", "festival"]):
        return "烟花特效 + 热闹 BGM"
    if any(token in text for token in ["pixel", "anime", "comic", "speed_lines", "hot_blood"]):
        return "动漫像素风 + 热血 BGM"
    if any(token in text for token in ["snow", "winter", "sad_piano"]):
        return "飘雪氛围 + 情绪 BGM"
    if any(token in text for token in ["cinematic", "film", "letterbox"]):
        return "电影转场 + 氛围 BGM"
    if any(token in text for token in ["product", "glow", "minimal", "warm_brand"]):
        return "产品柔光 + 清爽 BGM"
    return ["烟花特效 + 热闹 BGM", "像素风 + 热血 BGM", "飘雪氛围 + 情绪 BGM"][index % 3]


def _idea_lines(idea: str) -> list[str]:
    clean = idea.replace("\n", " ").strip()
    parts = [part.strip(" ，,。.!！?？") for part in clean.replace("，", "。").replace(",", "。").split("。")]
    lines = [part for part in parts if part]
    if not lines:
        return ["文字想法成片"]
    if len(lines) == 1 and len(lines[0]) > 18:
        return [lines[0][:18], lines[0][18:36]]
    return [line[:20] for line in lines[:2]]


def _project_name_from_idea(idea: str) -> str:
    clean = idea.replace("\n", " ").strip()
    return clean[:24] or "文字生成短视频"
