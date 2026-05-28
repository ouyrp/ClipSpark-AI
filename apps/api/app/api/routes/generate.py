from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.asset import Asset
from app.models.edit_plan import EditPlan
from app.models.project import Project
from app.models.render_job import RenderJob
from app.schemas.generate import EditPlanRead, GenerateRequest
from app.services.ai.fallback import fallback_edit_plans
from app.services.ai.free_provider import build_free_provider
from app.services.effects.library import effect_options_for_prompt, template_by_id, template_effect_options
from app.services.intelligence.strategy import build_intelligence_context
from app.services.storage.local_storage import LocalStorage
from app.services.video.analysis import analyze_asset
from app.services.video.render_service import render_cover_image, render_preview_clip

router = APIRouter(prefix="/projects/{project_id}/generate", tags=["generate"])


@router.post("", response_model=list[EditPlanRead])
def generate(project_id: str, payload: GenerateRequest, request: Request, db: Session = Depends(get_db)) -> list[EditPlan]:
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    asset = db.get(Asset, payload.asset_id)
    if not asset or asset.project_id != project_id:
        raise HTTPException(status_code=404, detail="Asset not found")
    primary_assets = _primary_assets(project_id, payload.asset_ids or [payload.asset_id], asset, db)
    if not primary_assets:
        primary_assets = [asset]
    bgm_asset = _requested_bgm_asset(project_id, payload.bgm_asset_id, db)

    template = template_by_id(payload.template_id)
    creative_tone = str((template or {}).get("tone") or payload.creative_tone or "auto")
    user_goal = _template_goal(payload.user_goal, template)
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
        "primary_assets": [
            {
                "id": item.id,
                "filename": item.filename,
                "duration_seconds": item.duration_seconds,
                "width": item.width,
                "height": item.height,
                "fps": item.fps,
            }
            for item in primary_assets
        ],
    }

    context["asset_analysis"] = analyze_asset(
        asset.original_url,
        asset.duration_seconds,
        str(request.base_url),
        payload.ai_provider,
    )
    style_variants = _style_variants_for_asset(creative_tone, context)
    context["style_variants"] = style_variants
    context["strategy_intelligence"] = build_intelligence_context(context, db)
    supplemental_assets = _supplemental_video_assets(project_id, asset.id, db, [item.id for item in primary_assets])
    audio_assets = _supplemental_audio_assets(project_id, db)
    if bgm_asset and all(item.id != bgm_asset.id for item in audio_assets):
        audio_assets = [bgm_asset, *audio_assets]
    image_assets = _supplemental_image_assets(project_id, db)
    context["supplemental_assets"] = [
        {
            "id": item.id,
            "filename": item.filename,
            "type": item.type,
            "duration_seconds": item.duration_seconds,
            "source": (item.asset_metadata or {}).get("source") if isinstance(item.asset_metadata, dict) else None,
            "license": (item.asset_metadata or {}).get("license") if isinstance(item.asset_metadata, dict) else None,
        }
        for item in supplemental_assets
    ]
    context["audio_assets"] = [
        {
            "id": item.id,
            "filename": item.filename,
            "source": (item.asset_metadata or {}).get("source") if isinstance(item.asset_metadata, dict) else None,
            "license": (item.asset_metadata or {}).get("license") if isinstance(item.asset_metadata, dict) else None,
        }
        for item in audio_assets
    ]
    context["image_assets"] = [
        {
            "id": item.id,
            "filename": item.filename,
            "source": (item.asset_metadata or {}).get("source") if isinstance(item.asset_metadata, dict) else None,
            "license": (item.asset_metadata or {}).get("license") if isinstance(item.asset_metadata, dict) else None,
        }
        for item in image_assets
    ]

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

    storage = LocalStorage()
    preview_url = storage.public_url_for_path(asset.original_url, str(request.base_url))
    edit_plans: list[EditPlan] = []
    for index, plan in enumerate(plans[: payload.version_count]):
        plan.setdefault("ai_trace", ai_trace)
        _prepare_plan_variant(plan, index, asset.duration_seconds, creative_tone, context["asset_analysis"], style_variants)
        _apply_template_to_plan(plan, template, index)
        _attach_platform_exports(plan, payload.target_platform)
        _attach_primary_asset_summary(plan, primary_assets)
        broll_paths = _assign_broll(plan, supplemental_assets, index, str(request.base_url))
        audio_paths = _assign_audio_bed(plan, audio_assets, index, str(request.base_url), payload.bgm_asset_id)
        image_paths = _assign_image_overlay(plan, image_assets, index, str(request.base_url))
        job = RenderJob(project_id=project_id, edit_plan_id="", status="running", progress=10)
        try:
            render_path = storage.new_render_path()
            job.progress = 35
            render_preview_clip(asset.original_url, render_path, plan, payload.aspect_ratio, broll_paths, audio_paths, image_paths)
            cover_path = storage.new_cover_path()
            job.progress = 80
            render_cover_image(render_path, cover_path, plan, payload.aspect_ratio)
            plan["preview_url"] = storage.public_url_for_path(render_path, str(request.base_url))
            plan["cover_url"] = storage.public_url_for_path(cover_path, str(request.base_url))
            plan["preview_type"] = "rendered_clip"
            plan["render_features"] = [
                "smart_trim",
                "multi_clip_timeline",
                "resize",
                "title_overlay",
                "style_effect",
                "rhythm_flash_overlay",
                "fade",
                "auto_bgm_mix",
                "source_audio_muted",
            ]
            if broll_paths:
                plan["render_features"].append("broll_overlay")
            if audio_paths:
                plan["render_features"].append("external_audio_mix")
            if image_paths:
                plan["render_features"].append("image_overlay")
            job.status = "succeeded"
            job.progress = 100
            job.output_video_url = plan["preview_url"]
            job.output_cover_url = plan["cover_url"]
        except Exception as exc:
            plan["preview_url"] = preview_url
            plan["preview_type"] = "source_clip"
            plan["render_error"] = str(exc)
            job.status = "failed"
            job.progress = 100
            job.error_message = str(exc)
        edit_plan = EditPlan(
            project_id=project_id,
            asset_id=asset.id,
            target_platform=payload.target_platform,
            aspect_ratio=payload.aspect_ratio,
            duration_seconds=plan.get("duration"),
            plan=plan,
            status="planned",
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


@router.get("/plans", response_model=list[EditPlanRead])
def list_edit_plans(project_id: str, db: Session = Depends(get_db)) -> list[EditPlan]:
    return list(db.scalars(select(EditPlan).where(EditPlan.project_id == project_id).order_by(EditPlan.created_at.desc())).all())


def _primary_assets(project_id: str, asset_ids: list[str], fallback: Asset, db: Session) -> list[Asset]:
    ordered_ids = [fallback.id]
    for asset_id in asset_ids:
        if asset_id and asset_id not in ordered_ids:
            ordered_ids.append(asset_id)
    assets = []
    for asset_id in ordered_ids[:8]:
        item = db.get(Asset, asset_id)
        if item and item.project_id == project_id and item.type in {"video", "source_video"} and item.original_url:
            assets.append(item)
    return assets


def _template_goal(user_goal: Optional[str], template: Optional[dict]) -> Optional[str]:
    if not template:
        return user_goal
    template_goal = str(template.get("goal") or "").strip()
    if user_goal and user_goal.strip() and user_goal.strip() != template_goal:
        return f"{template_goal}\n用户补充目标：{user_goal.strip()}"
    return template_goal or user_goal


def _template_summary(template: Optional[dict]) -> Optional[dict]:
    if not template:
        return None
    return {
        "id": template.get("id"),
        "name": template.get("name"),
        "tone": template.get("tone"),
        "platform": template.get("platform"),
        "ratio": template.get("ratio"),
        "tags": template.get("tags", []),
        "industry": template.get("industry", []),
        "effect_bundle": template.get("effect_bundle", []),
    }


def _requested_bgm_asset(project_id: str, asset_id: Optional[str], db: Session) -> Optional[Asset]:
    if not asset_id:
        return None
    item = db.get(Asset, asset_id)
    if not item or item.project_id != project_id:
        raise HTTPException(status_code=404, detail="BGM asset not found")
    if item.type not in {"audio", "source_audio"} or not item.original_url:
        raise HTTPException(status_code=400, detail="BGM asset must be an audio asset")
    return item


def _supplemental_video_assets(project_id: str, primary_asset_id: str, db: Session, preferred_asset_ids: Optional[list[str]] = None) -> list[Asset]:
    assets = db.scalars(select(Asset).where(Asset.project_id == project_id).order_by(Asset.created_at.desc())).all()
    preferred_ids = [asset_id for asset_id in (preferred_asset_ids or []) if asset_id != primary_asset_id]
    ordered = sorted(
        [
            item
            for item in assets
            if item.id != primary_asset_id and item.type in {"video", "source_video"} and item.original_url
        ],
        key=lambda item: preferred_ids.index(item.id) if item.id in preferred_ids else len(preferred_ids),
    )
    return ordered[:3]


def _attach_primary_asset_summary(plan: dict, primary_assets: list[Asset]) -> None:
    if len(primary_assets) <= 1:
        return
    plan["primary_assets"] = [
        {
            "id": item.id,
            "filename": item.filename,
            "duration_seconds": item.duration_seconds,
        }
        for item in primary_assets
    ]
    plan["timeline_summary"] = (
        f"{plan.get('timeline_summary', '已生成多片段时间线。')} 已接收 {len(primary_assets)} 个主视频素材，"
        "除首个主素材外会优先作为 B-roll/补充镜头参与画面包装。"
    )


def _attach_platform_exports(plan: dict, target_platform: str) -> None:
    title = str(plan.get("title") or "AI 自动剪辑短片").strip()
    hook = str(plan.get("hook") or "上传素材，AI 自动生成可发布短片。").strip()
    caption_lines = [str(line).strip() for line in plan.get("caption_lines", []) if str(line).strip()] if isinstance(plan.get("caption_lines"), list) else []
    keywords = _keywords_for_plan(plan)
    exports = {
        "douyin": {
            "title": _limit_text(title, 28),
            "tags": _unique_tags(["AI剪辑", "短视频", *keywords], 6),
            "caption": _limit_text(f"{hook} {' '.join(caption_lines[:2])}", 90),
        },
        "xiaohongshu": {
            "title": _limit_text(f"{title}｜{hook}", 36),
            "tags": _unique_tags(["AI工具", "视频剪辑", "内容创作", *keywords], 8),
            "caption": _limit_text(f"{hook}\n{chr(10).join(caption_lines[:3])}\n适合收藏后直接复用。", 180),
        },
        "tiktok": {
            "title": _limit_text(title, 34),
            "tags": _unique_tags(["AIvideo", "VideoEditing", "Shorts", *[item.replace(' ', '') for item in keywords]], 7),
            "caption": _limit_text(f"{hook} {title}", 110),
        },
        "bilibili": {
            "title": _limit_text(title, 80),
            "tags": _unique_tags(["AI剪辑", "短视频", "创作工具", *keywords], 10),
            "caption": _limit_text(f"{hook}\n{chr(10).join(caption_lines[:4])}\n\n由 ClipSpark AI 自动剪辑生成。", 250),
        },
    }
    plan["platform_exports"] = exports
    if target_platform in exports:
        plan["publish_copy"] = exports[target_platform]


def _keywords_for_plan(plan: dict) -> list[str]:
    text = " ".join(
        [
            str(plan.get("style_variant") or ""),
            str(plan.get("visual_style") or ""),
            str(plan.get("effect_style") or ""),
            str((plan.get("bgm") or {}).get("style") if isinstance(plan.get("bgm"), dict) else ""),
        ]
    ).lower()
    if any(token in text for token in ["fireworks", "festival", "喜庆", "烟花"]):
        return ["喜庆", "烟花", "活动"]
    if any(token in text for token in ["pixel", "anime", "hot_blood", "动漫"]):
        return ["动漫风", "像素风", "热血"]
    if any(token in text for token in ["snow", "winter", "sad", "季节"]):
        return ["季节感", "雪景", "氛围"]
    if "cinematic" in text:
        return ["电影感", "氛围短片"]
    return ["高光", "自动成片"]


def _unique_tags(tags: list[str], limit: int) -> list[str]:
    result = []
    for tag in tags:
        cleaned = str(tag).replace("#", "").strip()
        if cleaned and cleaned not in result:
            result.append(cleaned)
    return result[:limit]


def _limit_text(value: str, limit: int) -> str:
    return value[:limit].strip()


def _supplemental_audio_assets(project_id: str, db: Session) -> list[Asset]:
    assets = db.scalars(select(Asset).where(Asset.project_id == project_id).order_by(Asset.created_at.desc())).all()
    return [
        item
        for item in assets
        if item.type in {"audio", "source_audio"} and item.original_url
    ][:3]


def _supplemental_image_assets(project_id: str, db: Session) -> list[Asset]:
    assets = db.scalars(select(Asset).where(Asset.project_id == project_id).order_by(Asset.created_at.desc())).all()
    return [
        item
        for item in assets
        if item.type in {"image", "source_image"} and item.original_url
    ][:3]


def _assign_broll(plan: dict, supplemental_assets: list[Asset], index: int, base_url: str) -> list[str]:
    if not supplemental_assets:
        return []
    asset = supplemental_assets[index % len(supplemental_assets)]
    plan["broll_asset"] = {
        "id": asset.id,
        "filename": asset.filename,
        "type": asset.type,
        "source": (asset.asset_metadata or {}).get("source") if isinstance(asset.asset_metadata, dict) else None,
        "license": (asset.asset_metadata or {}).get("license") if isinstance(asset.asset_metadata, dict) else None,
        "preview_url": LocalStorage().public_url_for_path(asset.original_url, base_url),
    }
    plan["strategy_note"] = f"{plan.get('strategy_note', 'AI 已生成剪辑策略。')} 已自动叠加素材库 B-roll，增强画面层次。"
    return [asset.original_url]


def _assign_image_overlay(plan: dict, image_assets: list[Asset], index: int, base_url: str) -> list[str]:
    if not image_assets:
        return []
    asset = image_assets[index % len(image_assets)]
    plan["image_asset"] = {
        "id": asset.id,
        "filename": asset.filename,
        "type": asset.type,
        "source": (asset.asset_metadata or {}).get("source") if isinstance(asset.asset_metadata, dict) else None,
        "license": (asset.asset_metadata or {}).get("license") if isinstance(asset.asset_metadata, dict) else None,
        "preview_url": LocalStorage().public_url_for_path(asset.original_url, base_url),
    }
    plan["strategy_note"] = f"{plan.get('strategy_note', 'AI 已生成剪辑策略。')} 已叠加图片贴片，适合 Logo、产品图或氛围装饰。"
    return [asset.original_url]


def _assign_audio_bed(plan: dict, audio_assets: list[Asset], index: int, base_url: str, preferred_asset_id: Optional[str] = None) -> list[str]:
    if not audio_assets:
        return []
    asset, match_reason = _choose_audio_asset(plan, audio_assets, index, preferred_asset_id)
    plan["sfx_asset"] = {
        "id": asset.id,
        "filename": asset.filename,
        "type": asset.type,
        "source": (asset.asset_metadata or {}).get("source") if isinstance(asset.asset_metadata, dict) else None,
        "license": (asset.asset_metadata or {}).get("license") if isinstance(asset.asset_metadata, dict) else None,
        "preview_url": LocalStorage().public_url_for_path(asset.original_url, base_url),
        "match_reason": match_reason,
    }
    bgm = plan.get("bgm") if isinstance(plan.get("bgm"), dict) else {}
    bgm["external_audio"] = asset.filename
    bgm["external_audio_match_reason"] = match_reason
    lyric_segments = _lyric_segments_for_asset(asset)
    if lyric_segments:
        bgm["lyric_segments"] = lyric_segments[:6]
    plan["bgm"] = bgm
    if lyric_segments and not plan.get("music_lyric_lines"):
        plan["music_lyric_lines"] = [segment["text"] for segment in lyric_segments[:3]]
    plan["strategy_note"] = f"{plan.get('strategy_note', 'AI 已生成剪辑策略。')} 已混入素材库音效/BGM，原视频背景音保持静音。"
    return [asset.original_url]


def _choose_audio_asset(plan: dict, audio_assets: list[Asset], index: int, preferred_asset_id: Optional[str] = None) -> tuple[Asset, str]:
    if preferred_asset_id:
        for asset in audio_assets:
            if asset.id == preferred_asset_id:
                return asset, "用户指定 BGM"
    bgm = plan.get("bgm") if isinstance(plan.get("bgm"), dict) else {}
    style_text = " ".join(
        [
            str(plan.get("visual_style") or ""),
            str(plan.get("effect_style") or ""),
            str(bgm.get("style") or ""),
            str(plan.get("title") or ""),
            str(plan.get("hook") or ""),
        ]
    ).lower()
    keyword_groups = _audio_keywords_for_style(style_text)
    scored: list[tuple[int, int, Asset, str]] = []
    for order, asset in enumerate(audio_assets):
        metadata = asset.asset_metadata if isinstance(asset.asset_metadata, dict) else {}
        haystack = " ".join(
            [
                asset.filename or "",
                str(metadata.get("local_path") or ""),
                str(metadata.get("source") or ""),
            ]
        ).lower()
        score = 0
        matched: list[str] = []
        for weight, keywords in keyword_groups:
            hits = [keyword for keyword in keywords if keyword in haystack]
            if hits:
                score += weight * len(hits)
                matched.extend(hits[:2])
        has_lrc = bool(metadata.get("lyrics_path"))
        if has_lrc:
            score += 1
        scored.append((score, -order, asset, " / ".join(dict.fromkeys(matched)) if matched else ("含歌词" if has_lrc else "按顺序匹配")))
    best = max(scored, key=lambda item: (item[0], item[1]))
    return best[2], best[3]


def _audio_keywords_for_style(style_text: str) -> list[tuple[int, list[str]]]:
    if any(token in style_text for token in ["hot_blood", "pixel", "anime", "热血", "动漫"]):
        return [
            (5, ["热血", "燃", "摇滚", "rock", "黑豹", "新裤子", "trap", "劲歌", "无地自容"]),
            (2, ["快", "节奏", "live", "高能", "电音"]),
        ]
    if any(token in style_text for token in ["sad_piano", "snow", "winter", "伤感", "雪", "季节"]):
        return [
            (5, ["钢琴", "伤", "悲", "雪", "雨", "安静", "piano", "silence", "hurt"]),
            (2, ["陈奕迅", "回忆", "孤独", "慢", "温柔"]),
        ]
    if any(token in style_text for token in ["festival", "fireworks", "喜庆", "烟花", "热闹"]):
        return [
            (5, ["快乐", "喜", "烟花", "节日", "庆", "劲歌", "卡农"]),
            (2, ["快", "热闹", "live", "高能", "party"]),
        ]
    if any(token in style_text for token in ["cinematic", "电影"]):
        return [
            (5, ["电影", "sound", "silence", "blue", "pretty", "gold"]),
            (2, ["慢", "氛围", "温柔", "story"]),
        ]
    return [
        (3, ["快乐", "节奏", "快", "温柔", "piano"]),
        (1, ["mp3", "m4a", "wav"]),
    ]


def _lyric_segments_for_asset(asset: Asset) -> list[dict]:
    metadata = asset.asset_metadata if isinstance(asset.asset_metadata, dict) else {}
    lyrics_path = metadata.get("lyrics_path")
    if not lyrics_path:
        return []
    try:
        text = open(str(lyrics_path), "r", encoding="utf-8").read()
    except OSError:
        return []
    return _parse_lrc_segments(text)


def _parse_lrc_segments(text: str) -> list[dict]:
    segments = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("{"):
            continue
        if not line.startswith("[") or "]" not in line:
            continue
        time_text, lyric = line[1:].split("]", 1)
        lyric = lyric.strip()
        if not lyric:
            continue
        seconds = _lrc_time_to_seconds(time_text)
        if seconds is None:
            continue
        segments.append({"time": seconds, "text": lyric[:24]})
    return segments


def _lrc_time_to_seconds(value: str) -> Optional[float]:
    try:
        minute_text, second_text = value.split(":", 1)
        return int(minute_text) * 60 + float(second_text)
    except (ValueError, TypeError):
        return None


def _prepare_plan_variant(
    plan: dict,
    index: int,
    source_duration: Optional[float],
    creative_tone: str,
    asset_analysis: dict,
    style_variants: list[dict],
) -> None:
    plan["variant_index"] = index
    target_style = style_variants[index % len(style_variants)] if style_variants else {}
    plan["style_variant"] = target_style.get("label") or ["痛点开场版", "效率节奏版", "产品卖点版"][index % 3]
    options = effect_options_for_prompt(creative_tone)
    visual_styles = options.get("visual_styles") or ["vivid_pain_point", "fast_impact", "clean_product"]
    effect_styles = options.get("effect_styles") or ["vignette_focus", "rhythm_flash", "soft_glow"]
    bgm_styles = options.get("bgm_styles") or ["tech_pulse", "upbeat_drive", "warm_brand"]
    if target_style:
        plan["visual_style"] = target_style["visual_style"]
        plan["effect_style"] = target_style["effect_style"]
    else:
        if creative_tone != "auto":
            plan["visual_style"] = visual_styles[index % len(visual_styles)]
            plan["effect_style"] = effect_styles[index % len(effect_styles)]
        else:
            plan.setdefault("visual_style", visual_styles[index % len(visual_styles)])
            plan.setdefault("effect_style", effect_styles[index % len(effect_styles)])
    bgm = plan.get("bgm")
    if not isinstance(bgm, dict):
        bgm = {}
        plan["bgm"] = bgm
    if target_style:
        bgm["style"] = target_style["bgm_style"]
        bgm["volume"] = target_style["bgm_volume"]
    elif creative_tone != "auto":
        bgm["style"] = bgm_styles[index % len(bgm_styles)]
    else:
        bgm.setdefault("style", bgm_styles[index % len(bgm_styles)])
    bgm.setdefault("volume", 0.34)
    style_defaults = _style_defaults(str(plan.get("visual_style") or ""), str(plan.get("effect_style") or ""), str(bgm.get("style") or ""))
    if style_defaults:
        bgm["volume"] = max(_safe_bgm_volume(bgm.get("volume")), style_defaults["bgm_volume"])
        plan["style_variant"] = style_defaults["label"]
    if target_style:
        plan["hook"] = target_style["hook"]
        plan["title"] = target_style["title"]
        plan["caption_lines"] = target_style["caption_lines"]
        plan["cover"] = {**(plan.get("cover") if isinstance(plan.get("cover"), dict) else {}), "title": target_style["cover_title"]}
        plan["variant_goal"] = target_style["goal"]
    plan.setdefault("analysis_summary", asset_analysis.get("summary", "AI 已完成素材理解并生成剪辑策略。"))
    plan.setdefault("strategy_note", "AI 已根据上传素材分配三种差异化剪辑风格：素材匹配风、动漫风、季节氛围风。")
    asr_lines = _caption_lines_from_asr(asset_analysis)
    if asr_lines:
        plan["caption_lines"] = _merge_caption_lines(plan.get("caption_lines"), asr_lines)
    elif not isinstance(plan.get("caption_lines"), list):
        plan["caption_lines"] = [
            ["痛点放大", "AI 自动剪辑", "直接生成可发布版本"],
            ["节奏拉满", "高光前置", "快速出片"],
            ["卖点更清楚", "字幕自动包装", "适合预览发布"],
        ][index % 3]

    duration = max(float(source_duration or 0), 0)
    target_len = 28 if index == 0 else 24 if index == 1 else 32
    plan["clips"] = _timeline_clips_for_variant(duration, target_len, index)
    plan["duration"] = round(sum(clip["timeline_end"] - clip["timeline_start"] for clip in plan["clips"]), 2)
    plan["timeline_summary"] = f"已按 {len(plan['clips'])} 个片段拼接：开场钩子 / 高光补充 / 结尾记忆点。"


def _apply_template_to_plan(plan: dict, template: Optional[dict], index: int) -> None:
    if not template:
        return
    bundle = [str(item) for item in template.get("effect_bundle", []) if str(item)]
    plan["template"] = _template_summary(template)
    plan["template_id"] = template.get("id")
    plan["template_name"] = template.get("name")
    plan["template_tags"] = template.get("tags", [])
    plan["template_industry"] = template.get("industry", [])
    if bundle:
        plan["template_effect_bundle"] = bundle
        _apply_effect_bundle(plan, bundle, index)
    plan["strategy_note"] = (
        f"{plan.get('strategy_note', 'AI 已生成剪辑策略。')} "
        f"已套用「{template.get('name')}」模板，按模板的特效包、节奏和发布平台做成片包装。"
    )
    plan["timeline_summary"] = (
        f"{plan.get('timeline_summary', '已生成时间线。')} "
        f"模板目标：{str(template.get('goal') or '')[:80]}"
    )


def _apply_effect_bundle(plan: dict, bundle: list[str], index: int) -> None:
    visual_by_effect = {
        "letterbox_fade": "cinematic_warm",
        "film_grain": "cinematic_warm",
        "comic_flash": "anime_pop",
        "speed_lines": "anime_pop",
        "fireworks_pop": "festival_bright",
        "rhythm_flash": "fast_impact",
        "pixel_burst": "anime_pixel",
        "zoom_punch": "fast_impact",
        "soft_glow": "clean_product",
        "minimal_slide": "clean_product",
        "snow_fall": "winter_snow",
    }
    bgm_bundle = [item for item in bundle if item in {"cinematic_rise", "anime_upbeat", "festival_pulse", "upbeat_drive", "warm_brand", "hot_blood", "sad_piano"}]
    effect_bundle = [item for item in bundle if item not in {"cinematic_rise", "anime_upbeat", "festival_pulse", "upbeat_drive", "warm_brand", "hot_blood", "sad_piano"}]
    if effect_bundle:
        selected_effect = effect_bundle[index % len(effect_bundle)]
        plan["effect_style"] = selected_effect
        plan["visual_style"] = visual_by_effect.get(selected_effect, plan.get("visual_style", "vivid_pain_point"))
    if bgm_bundle:
        bgm = plan.get("bgm") if isinstance(plan.get("bgm"), dict) else {}
        bgm["style"] = bgm_bundle[index % len(bgm_bundle)]
        bgm["volume"] = max(_safe_bgm_volume(bgm.get("volume")), 0.4)
        plan["bgm"] = bgm


def _caption_lines_from_asr(asset_analysis: dict) -> list[str]:
    audio = asset_analysis.get("audio") if isinstance(asset_analysis.get("audio"), dict) else {}
    segments = audio.get("segments") if isinstance(audio.get("segments"), list) else []
    lines = [str(segment.get("text") or "").strip() for segment in segments if isinstance(segment, dict)]
    if not lines and audio.get("text"):
        text = str(audio.get("text") or "").strip()
        lines = [text[index : index + 18] for index in range(0, min(len(text), 54), 18)]
    return [line[:24] for line in lines if line][:3]


def _timeline_clips_for_variant(source_duration: float, target_len: int, index: int) -> list[dict]:
    if source_duration <= 0:
        lengths = [8, 8, max(target_len - 16, 6)]
        starts = [index * 3, index * 3 + 8, index * 3 + 16]
    else:
        usable_len = min(float(target_len), max(source_duration, 8))
        if source_duration < 14:
            lengths = [max(4, min(usable_len, source_duration))]
            starts = [0]
        else:
            first_len = min(8, usable_len * 0.34)
            second_len = min(9, usable_len * 0.33)
            third_len = max(5, usable_len - first_len - second_len)
            lengths = [first_len, second_len, third_len]
            anchors = [
                0.02 + index * 0.04,
                0.36 + index * 0.08,
                0.70 - index * 0.05,
            ]
            starts = [max(0, min(source_duration - length, source_duration * anchor)) for length, anchor in zip(lengths, anchors)]
    clips = []
    timeline = 0.0
    for start, length in zip(starts, lengths):
        safe_start = round(max(start, 0), 2)
        safe_length = round(max(length, 2.5), 2)
        clips.append(
            {
                "source_start": safe_start,
                "source_end": round(safe_start + safe_length, 2),
                "timeline_start": round(timeline, 2),
                "timeline_end": round(timeline + safe_length, 2),
                "role": ["hook", "proof", "ending"][len(clips) % 3],
            }
        )
        timeline += safe_length
    return clips[:3]


def _merge_caption_lines(current: object, asr_lines: list[str]) -> list[str]:
    base = [str(line).strip() for line in current if str(line).strip()] if isinstance(current, list) else []
    merged = []
    for line in asr_lines + base:
        if line not in merged:
            merged.append(line)
    return merged[:3]


def _safe_bgm_volume(value: object) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0.34
    return max(0, min(number, 1))


def _style_variants_for_asset(creative_tone: str, context: dict) -> list[dict]:
    inferred_tone = _infer_tone(creative_tone, context)
    first = {
        "festival": _style_variant(
            "喜庆烟花版",
            "festival_bright",
            "fireworks_pop",
            "festival_pulse",
            0.46,
            "热闹开场，喜气直接拉满。",
            "喜庆烟花高光版",
            ["喜庆氛围拉满", "烟花闪光开场", "热闹瞬间直接出片"],
            "喜庆高光",
            "匹配素材里的喜庆、活动或节日氛围，用红金色调、烟花闪光和热闹 BGM 放大情绪。",
        ),
        "cinematic": _style_variant(
            "电影质感版",
            "cinematic_warm",
            "letterbox_fade",
            "cinematic_rise",
            0.4,
            "先把故事感拉出来，再给观众情绪落点。",
            "电影质感叙事版",
            ["电影感开场", "情绪慢慢铺开", "重点画面更有故事"],
            "电影感封面",
            "匹配素材中的人物、场景和叙事感，用电影调色、淡入淡出和铺垫型 BGM。",
        ),
        "high_energy": _style_variant(
            "高能卡点版",
            "fast_impact",
            "rhythm_flash",
            "upbeat_drive",
            0.43,
            "高光直接前置，节奏先把人抓住。",
            "高能卡点爆发版",
            ["高光直接前置", "节奏拉满", "关键画面别眨眼"],
            "高能卡点",
            "匹配动作、活动和节奏素材，用闪白、鼓点和快速字幕增强完播感。",
        ),
        "clean_product": _style_variant(
            "产品卖点版",
            "clean_product",
            "soft_glow",
            "warm_brand",
            0.36,
            "卖点先讲清楚，画面干净更容易转化。",
            "产品卖点清爽版",
            ["卖点更清楚", "画面更干净", "适合直接发布"],
            "产品卖点",
            "匹配产品、探店和种草素材，用清爽字幕、柔和光效和品牌感 BGM。",
        ),
        "anime": _style_variant(
            "动漫弹出版",
            "anime_pop",
            "comic_flash",
            "anime_upbeat",
            0.42,
            "动漫弹幕感开场，让素材变得更轻快。",
            "动漫弹幕活力版",
            ["动漫感开场", "弹幕字幕更抓眼", "节奏轻快直接出片"],
            "动漫活力",
            "匹配轻快内容，用高饱和调色、漫画闪光和活力 BGM。",
        ),
    }.get(inferred_tone)
    if first is None:
        first = _style_variant(
            "素材匹配高光版",
            "vivid_pain_point",
            "vignette_focus",
            "tech_pulse",
            0.38,
            "先抓住素材里的高光，再剪成能发的版本。",
            "素材高光匹配版",
            ["素材高光前置", "AI 自动放大重点", "先给你能发的版本"],
            "高光剪辑",
            "根据上传素材的画面和目标自动选择高光片段、字幕和节奏。",
        )
    return [
        first,
        _style_variant(
            "动漫像素热血版",
            "anime_pixel",
            "pixel_burst",
            "hot_blood",
            0.44,
            "换成像素动漫感，同一段素材也能燃起来。",
            "动漫像素热血版",
            ["像素热血开场", "动漫感爆发", "燃一点再燃一点"],
            "动漫热血",
            "给同一素材做二创感包装，用像素化、速度线和热血 BGM 拉开风格差异。",
        ),
        _style_variant(
            "季节雪景伤感版",
            "winter_snow",
            "snow_fall",
            "sad_piano",
            0.4,
            "雪花落下来，同一段素材变成季节故事。",
            "季节雪景氛围版",
            ["雪花落下来", "情绪慢慢铺开", "季节氛围更有记忆点"],
            "季节氛围",
            "给同一素材增加季节/冬日氛围，用冷色调、雪花覆盖和钢琴 BGM 做情绪版。",
        ),
    ]


def _style_variant(
    label: str,
    visual_style: str,
    effect_style: str,
    bgm_style: str,
    bgm_volume: float,
    hook: str,
    title: str,
    caption_lines: list[str],
    cover_title: str,
    goal: str,
) -> dict:
    return {
        "label": label,
        "visual_style": visual_style,
        "effect_style": effect_style,
        "bgm_style": bgm_style,
        "bgm_volume": bgm_volume,
        "hook": hook,
        "title": title,
        "caption_lines": caption_lines,
        "cover_title": cover_title,
        "goal": goal,
    }


def _infer_tone(creative_tone: str, context: dict) -> str:
    if creative_tone and creative_tone != "auto":
        return creative_tone
    text = " ".join(
        [
            str(context.get("project_name") or ""),
            str(context.get("filename") or ""),
            str(context.get("user_goal") or ""),
            str(context.get("asset_analysis") or ""),
        ]
    ).lower()
    tone_keywords = [
        ("festival", ["喜庆", "烟花", "婚礼", "庆典", "开业", "年会", "春节", "新年", "过年", "活动", "festival", "wedding"]),
        ("anime", ["动漫", "二次元", "漫画", "anime", "comic"]),
        ("cinematic", ["电影", "情绪", "故事", "氛围", "cinematic", "story"]),
        ("high_energy", ["卡点", "高能", "节奏", "舞台", "运动", "爆款", "live", "dance"]),
        ("clean_product", ["产品", "卖点", "带货", "种草", "探店", "品牌", "product"]),
    ]
    for tone, keywords in tone_keywords:
        if any(keyword in text for keyword in keywords):
            return tone
    return "auto"


def _style_defaults(visual_style: str, effect_style: str, bgm_style: str) -> Optional[dict]:
    variants = [
        {
            "label": "喜庆烟花版",
            "visual_style": "festival_bright",
            "effect_style": "fireworks_pop",
            "bgm_style": "festival_pulse",
            "bgm_volume": 0.46,
            "hook": "热闹开场，喜气直接拉满。",
        },
        {
            "label": "动漫像素热血版",
            "visual_style": "anime_pixel",
            "effect_style": "pixel_burst",
            "bgm_style": "hot_blood",
            "bgm_volume": 0.44,
            "hook": "直接切成像素动漫感，热血 BGM 把情绪顶上去。",
        },
        {
            "label": "季节雪景伤感版",
            "visual_style": "winter_snow",
            "effect_style": "snow_fall",
            "bgm_style": "sad_piano",
            "bgm_volume": 0.4,
            "hook": "雪花落下来，氛围一下就变成故事感。",
        },
    ]
    for variant in variants:
        if (
            visual_style == variant["visual_style"]
            or effect_style == variant["effect_style"]
            or bgm_style == variant["bgm_style"]
        ):
            return variant
    return None
