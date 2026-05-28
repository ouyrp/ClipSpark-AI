from typing import Optional


EFFECT_LIBRARY = {
    "auto": {
        "label": "AI 自动判断",
        "visual_styles": [
            "vivid_pain_point",
            "fast_impact",
            "clean_product",
            "festival_bright",
            "anime_pixel",
            "winter_snow",
            "cinematic_warm",
            "anime_pop",
        ],
        "effect_styles": [
            "vignette_focus",
            "rhythm_flash",
            "soft_glow",
            "fireworks_pop",
            "pixel_burst",
            "snow_fall",
            "letterbox_fade",
            "comic_flash",
        ],
        "bgm_styles": [
            "tech_pulse",
            "upbeat_drive",
            "warm_brand",
            "festival_pulse",
            "hot_blood",
            "sad_piano",
            "cinematic_rise",
            "anime_upbeat",
        ],
    },
    "festival": {
        "label": "喜庆多风格",
        "visual_styles": ["festival_bright", "anime_pixel", "winter_snow"],
        "effect_styles": ["fireworks_pop", "pixel_burst", "snow_fall"],
        "bgm_styles": ["festival_pulse", "hot_blood", "sad_piano"],
    },
    "cinematic": {
        "label": "电影风",
        "visual_styles": ["cinematic_warm"],
        "effect_styles": ["letterbox_fade", "film_grain"],
        "bgm_styles": ["cinematic_rise"],
    },
    "anime": {
        "label": "动漫风",
        "visual_styles": ["anime_pop"],
        "effect_styles": ["comic_flash", "speed_lines"],
        "bgm_styles": ["anime_upbeat"],
    },
    "high_energy": {
        "label": "高能卡点",
        "visual_styles": ["fast_impact"],
        "effect_styles": ["rhythm_flash", "zoom_punch"],
        "bgm_styles": ["upbeat_drive"],
    },
    "clean_product": {
        "label": "干净产品风",
        "visual_styles": ["clean_product"],
        "effect_styles": ["soft_glow", "minimal_slide"],
        "bgm_styles": ["warm_brand"],
    },
}


def effect_options_for_prompt(tone: str) -> dict:
    return EFFECT_LIBRARY.get(tone) or EFFECT_LIBRARY["auto"]


def template_presets() -> list[dict]:
    return [
        {
            "id": "cinematic",
            "name": "电影风短片",
            "tone": "cinematic",
            "platform": "douyin",
            "ratio": "9:16",
            "goal": "剪出有电影质感的品牌短片，保留情绪铺垫、慢切和氛围字幕。",
            "tags": ["电影感", "胶片颗粒", "氛围 BGM"],
            "industry": ["品牌", "旅拍", "人物故事"],
            "effect_bundle": ["letterbox_fade", "film_grain", "cinematic_rise"],
        },
        {
            "id": "anime",
            "name": "动漫弹幕风",
            "tone": "anime",
            "platform": "douyin",
            "ratio": "9:16",
            "goal": "剪出节奏轻快的动漫风短片，加入弹出字幕、速度线和活力 BGM。",
            "tags": ["动漫风", "弹出字幕", "速度线"],
            "industry": ["二创", "活动", "年轻化品牌"],
            "effect_bundle": ["comic_flash", "speed_lines", "anime_upbeat"],
        },
        {
            "id": "festival",
            "name": "喜庆烟花版",
            "tone": "festival",
            "platform": "kuaishou",
            "ratio": "9:16",
            "goal": "剪出热闹喜庆的活动短片，强调开场冲击、烟花特效和高亮标题。",
            "tags": ["烟花", "闪光转场", "热闹"],
            "industry": ["婚礼", "开业", "活动"],
            "effect_bundle": ["fireworks_pop", "rhythm_flash", "festival_pulse"],
        },
        {
            "id": "high_energy",
            "name": "高能卡点版",
            "tone": "high_energy",
            "platform": "tiktok",
            "ratio": "9:16",
            "goal": "剪出高能卡点短片，把高光片段前置，强化节奏闪白和鼓点转场。",
            "tags": ["卡点", "闪白", "快节奏"],
            "industry": ["运动", "舞台", "直播切片"],
            "effect_bundle": ["rhythm_flash", "zoom_punch", "upbeat_drive"],
        },
        {
            "id": "clean_product",
            "name": "产品卖点版",
            "tone": "clean_product",
            "platform": "xiaohongshu",
            "ratio": "9:16",
            "goal": "剪出干净清爽的产品种草短片，突出卖点、字幕层级和封面可读性。",
            "tags": ["产品", "种草", "清爽"],
            "industry": ["电商", "探店", "SaaS"],
            "effect_bundle": ["soft_glow", "minimal_slide", "warm_brand"],
        },
    ]


def template_by_id(template_id: Optional[str]) -> Optional[dict]:
    if not template_id:
        return None
    for item in template_presets():
        if item["id"] == template_id:
            return item
    return None


def template_effect_options(template: Optional[dict], fallback_tone: str) -> dict:
    if not template:
        return effect_options_for_prompt(fallback_tone)
    tone = str(template.get("tone") or fallback_tone or "auto")
    options = dict(effect_options_for_prompt(tone))
    bundle = [str(item) for item in template.get("effect_bundle", []) if str(item)]
    if bundle:
        options["template_bundle"] = bundle
    return options
