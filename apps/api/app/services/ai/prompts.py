import json


def build_edit_plan_prompt(context: dict) -> str:
    compact = _compact_edit_context(context)
    return f"""
你是 ClipSpark AI 的短视频剪辑导演。请根据素材信息生成 {context["version_count"]} 个可发布短视频剪辑方案。

要求：
1. 只输出 JSON，不要输出 Markdown。
2. 每个方案适合 {context["target_platform"]} 平台。
3. 比例为 {context["aspect_ratio"]}。
4. 每个方案包含 title、hook、visual_style、effect_style、bgm、caption_lines、cover、publish_copy、analysis_summary。
5. 三个方案必须明显不同：不同剪辑片段、不同开头钩子、不同画面风格、不同节奏和不同音乐方向。
6. clips 只给 2 段粗略时间即可，后端会二次生成精细时间线；不能三个方案都取同一个时间段。
7. 用户选择的效果基调：{context.get("creative_tone", "auto")}。
8. 当前可用效果素材库和模板特效包见 compact_context.effect_options。
9. 本次必须生成 3 条明显不同的剪辑效果视频，严格参考 compact_context.style_variants。
10. 每个方案的 visual_style/effect_style/bgm.style 要优先使用对应 style_variants 中的值。
11. 如果上传素材偏喜庆/活动/节日，三条应分别是喜庆烟花风、动漫热血风、季节雪景氛围风。
12. 三个方案不仅标题不同，画面调色、叠加特效、字幕语气、BGM 情绪都必须不同。
13. 根据素材分析结果决定剪辑节奏、特效和字幕层，不要只套固定模板。
14. 使用 strategy_intelligence 里的行业策略、爆款样本、历史反馈和风格匹配结果优化剪辑。
15. caption_lines 给 2 到 3 条适合叠加到视频里的短字幕。
16. 如果素材缺少字幕，先按通用口播/产品介绍视频生成可执行剪辑策略。
17. 输出要短，每个字段不要长篇解释，analysis_summary 不超过 50 字。

compact_context：
{json.dumps(compact, ensure_ascii=False, separators=(",", ":"))}

输出 JSON 格式，必须使用 plans 作为数组键：
{{
  "plans": [
    {{
      "title": "短视频标题",
      "hook": "前三秒钩子",
      "visual_style": "festival_bright",
      "effect_style": "fireworks_pop",
      "bgm": {{"style": "festival_pulse", "volume": 0.42}},
      "caption_lines": ["短字幕1", "短字幕2", "短字幕3"],
      "clips": [{{"source_start": 0, "source_end": 8, "reason": "开场高光"}}],
      "cover": {{"source_time": 3, "title": "封面标题"}},
      "publish_copy": {{"caption": "发布文案", "hashtags": ["AI剪辑", "短视频"]}},
      "analysis_summary": "剪辑依据"
    }}
  ]
}}
"""


def _compact_edit_context(context: dict) -> dict:
    analysis = context.get("asset_analysis") if isinstance(context.get("asset_analysis"), dict) else {}
    vision = analysis.get("vision") if isinstance(analysis.get("vision"), dict) else {}
    audio = analysis.get("audio") if isinstance(analysis.get("audio"), dict) else {}
    template = context.get("template") if isinstance(context.get("template"), dict) else None
    return {
        "project": {
            "name": context.get("project_name"),
            "filename": context.get("filename"),
            "duration_seconds": context.get("duration_seconds"),
            "target_platform": context.get("target_platform"),
            "aspect_ratio": context.get("aspect_ratio"),
            "user_goal": _limit(context.get("user_goal"), 240),
            "creative_tone": context.get("creative_tone"),
            "text_to_video": bool(context.get("text_to_video")),
        },
        "template": template,
        "effect_options": _compact_effect_options(context.get("effect_options")),
        "style_variants": _limit_list(context.get("style_variants"), 3),
        "vision": {
            "status": vision.get("status", "unknown"),
            "summary": _limit(vision.get("summary") or analysis.get("summary"), 260),
            "recommended_tone": vision.get("recommended_tone"),
            "scenes": _compact_scenes(vision.get("scenes")),
        },
        "audio": {
            "status": audio.get("status", "unknown"),
            "text": _limit(audio.get("text"), 220),
            "segments": _compact_segments(audio.get("segments")),
        },
        "assets": {
            "primary": _compact_assets(context.get("primary_assets"), 6),
            "broll": _compact_assets(context.get("supplemental_assets"), 3),
            "audio": _compact_assets(context.get("audio_assets"), 3),
            "image": _compact_assets(context.get("image_assets"), 3),
        },
        "strategy": _compact_strategy(context.get("strategy_intelligence")),
    }


def _compact_effect_options(value: object) -> dict:
    if not isinstance(value, dict):
        return {}
    return {
        "visual_styles": _limit_list(value.get("visual_styles"), 8),
        "effect_styles": _limit_list(value.get("effect_styles"), 8),
        "bgm_styles": _limit_list(value.get("bgm_styles"), 8),
        "template_bundle": _limit_list(value.get("template_bundle"), 8),
    }


def _compact_scenes(value: object) -> list[dict]:
    scenes = _limit_list(value, 5)
    result = []
    for index, scene in enumerate(scenes):
        if not isinstance(scene, dict):
            continue
        result.append(
            {
                "frame": scene.get("frame", index + 1),
                "description": _limit(scene.get("description"), 120),
                "mood": _limit(scene.get("mood"), 40),
                "suggested_effect": _limit(scene.get("suggested_effect"), 40),
            }
        )
    return result


def _compact_segments(value: object) -> list[dict]:
    result = []
    for segment in _limit_list(value, 6):
        if isinstance(segment, dict):
            result.append(
                {
                    "start": segment.get("start"),
                    "end": segment.get("end"),
                    "text": _limit(segment.get("text"), 40),
                }
            )
    return result


def _compact_assets(value: object, limit: int) -> list[dict]:
    result = []
    for item in _limit_list(value, limit):
        if not isinstance(item, dict):
            continue
        result.append(
            {
                "id": item.get("id"),
                "filename": _limit(item.get("filename"), 60),
                "duration_seconds": item.get("duration_seconds"),
                "type": item.get("type"),
                "source": item.get("source"),
            }
        )
    return result


def _compact_strategy(value: object) -> dict:
    if not isinstance(value, dict):
        return {}
    return {
        "industry": _limit(value.get("industry"), 220),
        "viral_samples": _limit(value.get("viral_samples"), 260),
        "feedback": _limit(value.get("feedback"), 180),
        "style_matches": _limit(value.get("style_matches"), 220),
    }


def _limit_list(value: object, limit: int) -> list:
    if not isinstance(value, list):
        return []
    return value[:limit]


def _limit(value: object, limit: int) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    else:
        text = str(value)
    return text[:limit]
