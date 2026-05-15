def fallback_edit_plans(context: dict) -> list[dict]:
    version_count = max(1, min(context.get("version_count", 3), 5))
    platform = context.get("target_platform", "douyin")
    ratio = context.get("aspect_ratio", "9:16")
    is_festival = context.get("creative_tone") == "festival" or _looks_festival(context)
    base_titles = (
        ["喜庆烟花开场版", "活动高光卡点版", "祝福氛围封面版", "热闹现场版", "金色闪光版"]
        if is_festival
        else ["痛点开场版", "效率提升版", "产品卖点版", "教程拆解版", "种草推荐版"]
    )
    styles = [
        ("vivid_pain_point", "vignette_focus", "tech_pulse", ["剪视频太慢？", "AI 自动剪出重点", "先给你能发的版本"]),
        ("fast_impact", "rhythm_flash", "upbeat_drive", ["节奏拉满", "高光直接前置", "快速生成 3 条短片"]),
        ("clean_product", "soft_glow", "warm_brand", ["产品卖点更清楚", "字幕和标题自动包装", "适合直接预览发布"]),
        ("fast_impact", "rhythm_flash", "upbeat_drive", ["教程重点拆出来", "少剪一点，多发一点"]),
        ("clean_product", "soft_glow", "warm_brand", ["种草表达更自然", "封面文案一起生成"]),
    ]
    if is_festival:
        styles = [
            ("festival_bright", "fireworks_pop", "festival_pulse", ["喜庆氛围拉满", "烟花闪光开场", "热闹瞬间直接出片"]),
            ("anime_pixel", "pixel_burst", "hot_blood", ["像素热血开场", "动漫感爆发", "燃一点再燃一点"]),
            ("winter_snow", "snow_fall", "sad_piano", ["雪花落下来", "情绪慢慢铺开", "伤感 BGM 更有记忆点"]),
        ]
    plans = []
    for index in range(version_count):
        start = index * 10
        end = start + 35
        visual_style, effect_style, bgm_style, captions = styles[index % len(styles)]
        plans.append(
            {
                "title": f"AI 一键剪辑短视频 - {base_titles[index]}",
                "hook": "热闹开场，喜气直接拉满。" if is_festival else "剪视频太慢？让 AI 先帮你剪出能发的版本。",
                "target_platform": platform,
                "aspect_ratio": ratio,
                "duration": 35,
                "clips": [
                    {
                        "source_start": start,
                        "source_end": end,
                        "timeline_start": 0,
                        "timeline_end": 35,
                        "reason": "MVP 阶段缺少字幕和场景分析，先生成可执行的候选片段。",
                    }
                ],
                "subtitle_style": {
                    "font_size": 48,
                    "position": "bottom",
                    "keyword_highlight": True,
                },
                "visual_style": visual_style,
                "effect_style": effect_style,
                "bgm": {"style": bgm_style, "volume": [0.46, 0.44, 0.4][index % 3] if is_festival else 0.34},
                "caption_lines": captions,
                "cover": {"source_time": start + 3, "title": base_titles[index]},
                "publish_copy": {
                    "caption": "喜庆现场高光已剪好，热闹氛围直接拉满。" if is_festival else "上传长视频，AI 自动生成可发布短视频。",
                    "hashtags": ["喜庆氛围", "活动视频", "烟花特效"] if is_festival else ["AI剪辑", "短视频工具", "内容创作"],
                },
            }
        )
    return plans


def _looks_festival(context: dict) -> bool:
    text = " ".join(
        [
            str(context.get("user_goal") or ""),
            str(context.get("asset_analysis") or ""),
            str(context.get("project_name") or ""),
        ]
    ).lower()
    keywords = ["喜庆", "烟花", "婚礼", "庆典", "开业", "年会", "春节", "新年", "过年", "活动", "festival", "wedding"]
    return any(keyword in text for keyword in keywords)
