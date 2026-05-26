import math
import subprocess
from pathlib import Path
from typing import Optional

import imageio_ffmpeg


FONT_FILE = "/System/Library/Fonts/STHeiti Medium.ttc"


def render_preview_clip(
    source_path: str,
    output_path: str,
    plan: dict,
    aspect_ratio: str,
    supplemental_paths: Optional[list[str]] = None,
    audio_paths: Optional[list[str]] = None,
    image_paths: Optional[list[str]] = None,
) -> None:
    variant = int(plan.get("variant_index") or 0) % 3
    segments = _timeline_segments(plan)
    duration = _timeline_duration(segments)
    title = str(plan.get("title") or "ClipSpark AI")
    hook = str(plan.get("hook") or "")
    width, height = _target_size(aspect_ratio)
    fade_out_start = max(duration - 0.45, 0)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    style = _style_for_plan(plan, variant)
    caption = _caption_text(plan, style)
    bgm_volume = _bgm_volume(plan)
    bass_volume = style["bass_volume"] * (bgm_volume / 0.22)
    lead_volume = style["lead_volume"] * (bgm_volume / 0.22)
    sparkle_volume = style["sparkle_volume"] * (bgm_volume / 0.22)

    video_filter = _timeline_video_filter(segments, width, height, style, fade_out_start, title, hook, caption, plan)

    broll_path = supplemental_paths[0] if supplemental_paths else ""
    audio_path = audio_paths[0] if audio_paths else ""
    image_path = image_paths[0] if image_paths else ""
    if broll_path:
        _render_preview_with_broll(
            ffmpeg,
            source_path,
            broll_path,
            audio_path,
            image_path,
            output_path,
            video_filter,
            duration,
            fade_out_start,
            style,
            bgm_volume,
            width,
            height,
        )
        return

    command = [
        ffmpeg,
        "-y",
        "-i",
        source_path,
        "-f",
        "lavfi",
        "-t",
        str(duration),
        "-i",
        f"sine=frequency={style['bass']}:sample_rate=44100",
        "-f",
        "lavfi",
        "-t",
        str(duration),
        "-i",
        f"sine=frequency={style['lead']}:sample_rate=44100",
        "-f",
        "lavfi",
        "-t",
        str(duration),
        "-i",
        f"sine=frequency={style['sparkle']}:sample_rate=44100",
    ]
    image_input_index: Optional[int] = None
    if image_path:
        image_input_index = 4
        command.extend(["-loop", "1", "-t", str(duration), "-i", image_path])
    filter_complex = (
        f"[0:v]{video_filter}[base];"
        f"[1:a]volume={bass_volume:.3f},tremolo=f={style['pulse']}:d=0.58[a1];"
        f"[2:a]volume={lead_volume:.3f},tremolo=f={style['pulse'] + 2}:d=0.62,aecho=0.8:0.65:80:0.25[a2];"
        f"[3:a]volume={sparkle_volume:.3f},tremolo=f={style['pulse'] * 2}:d=0.75,aecho=0.8:0.55:45:0.20[a3];"
    )
    if image_input_index is not None:
        filter_complex += _image_overlay_filter(image_input_index, width, "base", "v")
        next_input_index = 5
    else:
        filter_complex += "[base]null[v];"
        next_input_index = 4
    if audio_path:
        command.extend(["-stream_loop", "-1", "-i", audio_path])
        filter_complex += (
            f"[{next_input_index}:a]atrim=start=0:duration={duration},asetpts=PTS-STARTPTS,"
            "volume=0.20,afade=t=in:st=0:d=0.25,"
            f"afade=t=out:st={fade_out_start}:d=0.4[a4];"
            "[a1][a2][a3][a4]amix=inputs=4:duration=shortest:dropout_transition=0,"
        )
    else:
        filter_complex += "[a1][a2][a3]amix=inputs=3:duration=shortest:dropout_transition=0,"
    filter_complex += (
        "alimiter=limit=0.88,"
        "afade=t=in:st=0:d=0.35,"
        f"afade=t=out:st={fade_out_start}:d=0.4[a]"
    )
    command.extend([
        "-filter_complex",
        filter_complex,
        "-map",
        "[v]",
        "-map",
        "[a]",
        "-r",
        "30",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-movflags",
        "+faststart",
        output_path,
    ])

    _run(command)


def _render_preview_with_broll(
    ffmpeg: str,
    source_path: str,
    broll_path: str,
    audio_path: str,
    image_path: str,
    output_path: str,
    base_video_filter: str,
    duration: float,
    fade_out_start: float,
    style: dict,
    bgm_volume: float,
    width: int,
    height: int,
) -> None:
    bass_volume = style["bass_volume"] * (bgm_volume / 0.22)
    lead_volume = style["lead_volume"] * (bgm_volume / 0.22)
    sparkle_volume = style["sparkle_volume"] * (bgm_volume / 0.22)
    overlay_w = max(320, int(width * 0.42))
    command = [
        ffmpeg,
        "-y",
        "-i",
        source_path,
        "-stream_loop",
        "-1",
        "-i",
        broll_path,
        "-f",
        "lavfi",
        "-t",
        str(duration),
        "-i",
        f"sine=frequency={style['bass']}:sample_rate=44100",
        "-f",
        "lavfi",
        "-t",
        str(duration),
        "-i",
        f"sine=frequency={style['lead']}:sample_rate=44100",
        "-f",
        "lavfi",
        "-t",
        str(duration),
        "-i",
        f"sine=frequency={style['sparkle']}:sample_rate=44100",
    ]
    filter_complex = (
        f"[0:v]{base_video_filter}[base];"
        f"[1:v]trim=start=0:duration={duration},setpts=PTS-STARTPTS,"
        f"scale={overlay_w}:-1:force_original_aspect_ratio=decrease,"
        "format=rgba,colorchannelmixer=aa=0.86,"
        "drawbox=x=0:y=0:w=iw:h=ih:color=white@0.42:t=3[ov];"
        f"[base][ov]overlay=x=W-w-52:y=H-h-238:enable='between(t\\,4\\,{max(duration - 3, 5):.2f})'[withbroll];"
        f"[2:a]volume={bass_volume:.3f},tremolo=f={style['pulse']}:d=0.58[a1];"
        f"[3:a]volume={lead_volume:.3f},tremolo=f={style['pulse'] + 2}:d=0.62,aecho=0.8:0.65:80:0.25[a2];"
        f"[4:a]volume={sparkle_volume:.3f},tremolo=f={style['pulse'] * 2}:d=0.75,aecho=0.8:0.55:45:0.20[a3];"
    )
    if image_path:
        command.extend(["-loop", "1", "-t", str(duration), "-i", image_path])
        filter_complex += _image_overlay_filter(5, width, "withbroll", "v")
        next_input_index = 6
    else:
        filter_complex += "[withbroll]null[v];"
        next_input_index = 5
    if audio_path:
        command.extend(["-stream_loop", "-1", "-i", audio_path])
        filter_complex += (
            f"[{next_input_index}:a]atrim=start=0:duration={duration},asetpts=PTS-STARTPTS,"
            "volume=0.20,afade=t=in:st=0:d=0.25,"
            f"afade=t=out:st={fade_out_start}:d=0.4[a4];"
            "[a1][a2][a3][a4]amix=inputs=4:duration=shortest:dropout_transition=0,"
        )
    else:
        filter_complex += "[a1][a2][a3]amix=inputs=3:duration=shortest:dropout_transition=0,"
    filter_complex += (
        "alimiter=limit=0.88,"
        "afade=t=in:st=0:d=0.35,"
        f"afade=t=out:st={fade_out_start}:d=0.4[a]"
    )
    command.extend([
        "-filter_complex",
        filter_complex,
        "-map",
        "[v]",
        "-map",
        "[a]",
        "-r",
        "30",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-movflags",
        "+faststart",
        "-shortest",
        output_path,
    ])
    _run(command)


def _image_overlay_filter(input_index: int, width: int, base_label: str, output_label: str) -> str:
    sticker_w = max(220, int(width * 0.22))
    return (
        f"[{input_index}:v]scale={sticker_w}:-1:force_original_aspect_ratio=decrease,"
        "format=rgba,colorchannelmixer=aa=0.82,"
        "drawbox=x=0:y=0:w=iw:h=ih:color=white@0.38:t=3[sticker];"
        f"[{base_label}][sticker]overlay=x=W-w-46:y=324:enable='between(t\\,1.2\\,999)'[{output_label}];"
    )


def render_text_video(output_path: str, plan: dict, aspect_ratio: str) -> None:
    variant = int(plan.get("variant_index") or 0) % 3
    width, height = _target_size(aspect_ratio)
    duration = _text_duration(plan)
    fade_out_start = max(duration - 0.45, 0)
    title = str(plan.get("title") or "ClipSpark AI")
    hook = str(plan.get("hook") or "把想法直接变成短视频")
    style = _style_for_plan(plan, variant)
    caption = _caption_text(plan, style)
    bgm_volume = _bgm_volume(plan)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

    video_filter = ",".join(
        [
            "setpts=PTS-STARTPTS",
            "format=yuv420p",
            style["eq"],
            style["effect"],
            "drawbox=x=0:y=0:w=iw:h=ih:color=0xdbeafe@0.42:t=fill",
            style["motion"],
            style["flash"],
            "fade=t=in:st=0:d=0.35",
            f"fade=t=out:st={fade_out_start}:d=0.4",
            "drawbox=x=42:y=118:w=iw-84:h=520:color=0x0f172a@0.46:t=fill",
            style["accent"],
            _drawtext(title, 74, 178, 64),
            _drawtext(hook, 74, 310, 42),
            "drawbox=x=74:y=474:w=iw-148:h=6:color=white@0.72:t=fill",
            _drawtext(caption, 74, 540, 34),
            "drawbox=x=0:y=ih-260:w=iw:h=260:color=0x0f172a@0.34:t=fill",
            _drawtext("AI 自动生成脚本 / 字幕 / 特效 / BGM", 74, "h-178", 34),
            *_caption_segment_draw_filters(plan),
        ]
    )

    _render_generated_video(ffmpeg, output_path, video_filter, duration, fade_out_start, style, bgm_volume, width, height)


def render_cover_image(video_path: str, output_path: str, plan: dict, aspect_ratio: str) -> None:
    variant = int(plan.get("variant_index") or 0) % 3
    width, height = _target_size(aspect_ratio)
    style = _style_for_plan(plan, variant)
    title = str((plan.get("cover") or {}).get("title") or plan.get("title") or "ClipSpark AI")
    hook = str(plan.get("hook") or "")
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    filter_chain = ",".join(
        [
            f"scale={width}:{height}:force_original_aspect_ratio=increase",
            f"crop={width}:{height}",
            style["eq"],
            style["effect"],
            style["motion"],
            "drawbox=x=0:y=0:w=iw:h=ih:color=black@0.18:t=fill",
            "drawbox=x=0:y=0:w=iw:h=360:color=black@0.52:t=fill",
            style["accent"],
            _drawtext(title, 54, 82, 72),
            _drawtext(hook, 58, 210, 42),
            "drawbox=x=48:y=h-210:w=360:h=86:color=white@0.92:t=fill",
            _drawtext("ClipSpark AI", 74, "h-188", 36, "black"),
        ]
    )
    command = [
        ffmpeg,
        "-y",
        "-ss",
        "0.6",
        "-i",
        video_path,
        "-frames:v",
        "1",
        "-vf",
        filter_chain,
        "-q:v",
        "2",
        output_path,
    ]
    _run(command)


def _render_generated_video(
    ffmpeg: str,
    output_path: str,
    video_filter: str,
    duration: float,
    fade_out_start: float,
    style: dict,
    bgm_volume: float,
    width: int,
    height: int,
) -> None:
    bass_volume = style["bass_volume"] * (bgm_volume / 0.22)
    lead_volume = style["lead_volume"] * (bgm_volume / 0.22)
    sparkle_volume = style["sparkle_volume"] * (bgm_volume / 0.22)
    command = [
        ffmpeg,
        "-y",
        "-f",
        "lavfi",
        "-t",
        str(duration),
        "-i",
        f"color=c=0xcfeeff:s={width}x{height}:r=30",
        "-f",
        "lavfi",
        "-t",
        str(duration),
        "-i",
        f"sine=frequency={style['bass']}:sample_rate=44100",
        "-f",
        "lavfi",
        "-t",
        str(duration),
        "-i",
        f"sine=frequency={style['lead']}:sample_rate=44100",
        "-f",
        "lavfi",
        "-t",
        str(duration),
        "-i",
        f"sine=frequency={style['sparkle']}:sample_rate=44100",
        "-filter_complex",
        f"[0:v]{video_filter}[v];"
        f"[1:a]volume={bass_volume:.3f},tremolo=f={style['pulse']}:d=0.58[a1];"
        f"[2:a]volume={lead_volume:.3f},tremolo=f={style['pulse'] + 2}:d=0.62,aecho=0.8:0.65:80:0.25[a2];"
        f"[3:a]volume={sparkle_volume:.3f},tremolo=f={style['pulse'] * 2}:d=0.75,aecho=0.8:0.55:45:0.20[a3];"
        "[a1][a2][a3]amix=inputs=3:duration=shortest:dropout_transition=0,"
        "alimiter=limit=0.88,"
        "afade=t=in:st=0:d=0.35,"
        f"afade=t=out:st={fade_out_start}:d=0.4[a]",
        "-map",
        "[v]",
        "-map",
        "[a]",
        "-r",
        "30",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-movflags",
        "+faststart",
        output_path,
    ]
    _run(command)


def _render_without_source_audio(
    ffmpeg: str,
    source_path: str,
    output_path: str,
    video_filter: str,
    duration: float,
    fade_out_start: float,
    style: dict,
    bgm_volume: float,
) -> None:
    bass_volume = style["bass_volume"] * (bgm_volume / 0.22)
    lead_volume = style["lead_volume"] * (bgm_volume / 0.22)
    sparkle_volume = style["sparkle_volume"] * (bgm_volume / 0.22)
    command = [
        ffmpeg,
        "-y",
        "-i",
        source_path,
        "-f",
        "lavfi",
        "-t",
        str(duration),
        "-i",
        f"sine=frequency={style['bass']}:sample_rate=44100",
        "-f",
        "lavfi",
        "-t",
        str(duration),
        "-i",
        f"sine=frequency={style['lead']}:sample_rate=44100",
        "-f",
        "lavfi",
        "-t",
        str(duration),
        "-i",
        f"sine=frequency={style['sparkle']}:sample_rate=44100",
        "-filter_complex",
        f"[0:v]{video_filter}[v];"
        f"[1:a]volume={bass_volume:.3f},tremolo=f={style['pulse']}:d=0.58[a1];"
        f"[2:a]volume={lead_volume:.3f},tremolo=f={style['pulse'] + 2}:d=0.62,aecho=0.8:0.65:80:0.25[a2];"
        f"[3:a]volume={sparkle_volume:.3f},tremolo=f={style['pulse'] * 2}:d=0.75,aecho=0.8:0.55:45:0.20[a3];"
        "[a1][a2][a3]amix=inputs=3:duration=shortest:dropout_transition=0,"
        "alimiter=limit=0.88,"
        "afade=t=in:st=0:d=0.35,"
        f"afade=t=out:st={fade_out_start}:d=0.4[a]",
        "-map",
        "[v]",
        "-map",
        "[a]",
        "-r",
        "30",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-movflags",
        "+faststart",
        output_path,
    ]
    _run(command)


def _run(command: list[str]) -> None:
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr[-1200:] or "FFmpeg render failed")


def _first_clip(plan: dict) -> dict:
    clips = plan.get("clips")
    if isinstance(clips, list) and clips:
        first = clips[0]
        if isinstance(first, dict):
            return first
    return {"source_start": 0, "source_end": 35}


def _timeline_segments(plan: dict) -> list[dict]:
    clips = plan.get("clips")
    raw_clips = [clip for clip in clips if isinstance(clip, dict)] if isinstance(clips, list) else []
    if not raw_clips:
        raw_clips = [_first_clip(plan)]
    segments = []
    for clip in raw_clips[:4]:
        start = _safe_float(clip.get("source_start"), 0)
        end = _safe_float(clip.get("source_end"), start + 8)
        length = max(2.5, min(18, end - start))
        segments.append({"source_start": start, "duration": length})
    if not segments:
        segments.append({"source_start": 0, "duration": 8})
    return segments


def _timeline_duration(segments: list[dict]) -> float:
    return max(8, min(60, sum(_safe_float(segment.get("duration"), 0) for segment in segments)))


def _timeline_video_filter(
    segments: list[dict],
    width: int,
    height: int,
    style: dict,
    fade_out_start: float,
    title: str,
    hook: str,
    caption: str,
    plan: dict,
) -> str:
    if len(segments) == 1:
        segment = segments[0]
        per_clip = [
            f"trim=start={segment['source_start']}:duration={segment['duration']}",
            "setpts=PTS-STARTPTS",
            f"scale={width}:{height}:force_original_aspect_ratio=increase",
            f"crop={width}:{height}",
        ]
        head = ",".join(per_clip)
    else:
        split_labels = "".join(f"[src{index}]" for index in range(len(segments)))
        parts = [f"split={len(segments)}{split_labels}"]
        clip_labels = []
        for index, segment in enumerate(segments):
            label = f"clip{index}"
            clip_labels.append(f"[{label}]")
            parts.append(
                f"[src{index}]"
                + ",".join(
                    [
                        f"trim=start={segment['source_start']}:duration={segment['duration']}",
                        "setpts=PTS-STARTPTS",
                        f"scale={width}:{height}:force_original_aspect_ratio=increase",
                        f"crop={width}:{height}",
                        _transition_filter(index),
                    ]
                )
                + f"[{label}]"
            )
        parts.append("".join(clip_labels) + f"concat=n={len(segments)}:v=1:a=0")
        head = ";".join(parts)

    tail = ",".join(
        [
            style["eq"],
            "unsharp=5:5:0.6:3:3:0.2",
            style["effect"],
            style["motion"],
            style["flash"],
            "fade=t=in:st=0:d=0.35",
            f"fade=t=out:st={fade_out_start}:d=0.4",
            "drawbox=x=0:y=0:w=iw:h=270:color=black@0.46:t=fill",
            style["accent"],
            _drawtext(title, 48, 56, 54),
            _drawtext(hook, 48, 142, 38),
            "drawbox=x=0:y=ih-180:w=iw:h=180:color=black@0.28:t=fill",
            _drawtext(caption, 48, "h-118", 34),
            *_caption_segment_draw_filters(plan),
            *_lyric_draw_filters(plan),
        ]
    )
    return f"{head},{tail}"


def _transition_filter(index: int) -> str:
    if index % 3 == 1:
        return "fade=t=in:st=0:d=0.16"
    if index % 3 == 2:
        return "tblend=all_mode=lighten:all_opacity=0.08"
    return "fade=t=in:st=0:d=0.10"


def _text_duration(plan: dict) -> float:
    duration = _safe_float(plan.get("duration"), 28)
    if duration <= 0:
        clip = _first_clip(plan)
        duration = _safe_float(clip.get("timeline_end"), 28) - _safe_float(clip.get("timeline_start"), 0)
    return max(12, min(duration, 45))


def _safe_float(value: object, fallback: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return fallback
    if not math.isfinite(number):
        return fallback
    return max(number, 0)


def _target_size(aspect_ratio: str) -> tuple[int, int]:
    if aspect_ratio == "16:9":
        return 1920, 1080
    if aspect_ratio == "1:1":
        return 1080, 1080
    return 1080, 1920


def _style_for_plan(plan: dict, variant: int) -> dict:
    styles = [
        {
            "label": "痛点开场版",
            "visual_style": "vivid_pain_point",
            "effect_style": "vignette_focus",
            "bgm_style": "tech_pulse",
            "eq": "eq=contrast=1.12:saturation=1.22:brightness=0.01",
            "effect": "vignette=angle=PI/5:mode=backward",
            "motion": "drawbox=x=36:y=420:w=10:h=520:color=0x1677ff@0.38:t=fill",
            "flash": "drawbox=x=0:y=0:w=iw:h=ih:color=white@0.10:t=fill:enable='lt(mod(t\\,0.85)\\,0.055)'",
            "accent": "drawbox=x=0:y=0:w=18:h=ih:color=0x1677ff@0.9:t=fill",
            "bass": 196,
            "lead": 392,
            "sparkle": 784,
            "pulse": 4,
            "bass_volume": 0.16,
            "lead_volume": 0.09,
            "sparkle_volume": 0.045,
        },
        {
            "label": "效率节奏版",
            "visual_style": "fast_impact",
            "effect_style": "rhythm_flash",
            "bgm_style": "upbeat_drive",
            "eq": "eq=contrast=1.18:saturation=1.35:brightness=0.025",
            "effect": "tblend=all_mode=lighten:all_opacity=0.10",
            "motion": "drawbox=x=0:y=ih*0.58:w=iw:h=10:color=0x16a34a@0.55:t=fill",
            "flash": "drawbox=x=0:y=0:w=iw:h=ih:color=white@0.16:t=fill:enable='lt(mod(t\\,0.42)\\,0.045)'",
            "accent": "drawbox=x=0:y=0:w=iw:h=14:color=0x16a34a@0.9:t=fill",
            "bass": 247,
            "lead": 494,
            "sparkle": 988,
            "pulse": 7,
            "bass_volume": 0.18,
            "lead_volume": 0.105,
            "sparkle_volume": 0.052,
        },
        {
            "label": "产品卖点版",
            "visual_style": "clean_product",
            "effect_style": "soft_glow",
            "bgm_style": "warm_brand",
            "eq": "eq=contrast=1.05:saturation=1.12:brightness=0.04",
            "effect": "gblur=sigma=0.22",
            "motion": "drawbox=x=64:y=ih-330:w=iw-128:h=4:color=0xf59e0b@0.68:t=fill",
            "flash": "drawbox=x=0:y=0:w=iw:h=ih:color=0xf8fafc@0.08:t=fill:enable='lt(mod(t\\,1.2)\\,0.06)'",
            "accent": "drawbox=x=iw-18:y=0:w=18:h=ih:color=0xf59e0b@0.9:t=fill",
            "bass": 220,
            "lead": 330,
            "sparkle": 660,
            "pulse": 5,
            "bass_volume": 0.15,
            "lead_volume": 0.1,
            "sparkle_volume": 0.045,
        },
        {
            "label": "喜庆烟花版",
            "visual_style": "festival_bright",
            "effect_style": "fireworks_pop",
            "bgm_style": "festival_pulse",
            "eq": "eq=contrast=1.2:saturation=1.72:brightness=0.045",
            "effect": (
                "drawbox=x=92:y=172:w=54:h=54:color=0xffd166@0.95:t=fill:"
                "enable='lt(mod(t\\,1.2)\\,0.28)',"
                "drawbox=x=34:y=202:w=150:h=12:color=0xffd166@0.9:t=fill:"
                "enable='lt(mod(t\\,1.2)\\,0.28)',"
                "drawbox=x=112:y=132:w=12:h=150:color=0xffd166@0.9:t=fill:"
                "enable='lt(mod(t\\,1.2)\\,0.28)',"
                "drawbox=x=iw-188:y=278:w=62:h=62:color=0xff4ecd@0.9:t=fill:"
                "enable='between(mod(t\\,1.35)\\,0.28\\,0.56)',"
                "drawbox=x=iw-258:y=308:w=210:h=11:color=0xff4ecd@0.86:t=fill:"
                "enable='between(mod(t\\,1.35)\\,0.28\\,0.56)',"
                "drawbox=x=iw-157:y=238:w=11:h=210:color=0xff4ecd@0.86:t=fill:"
                "enable='between(mod(t\\,1.35)\\,0.28\\,0.56)',"
                "drawbox=x=iw*0.5-34:y=ih*0.28:w=68:h=68:color=0xffffff@0.82:t=fill:"
                "enable='between(mod(t\\,1.55)\\,0.62\\,0.9)',"
                "drawbox=x=iw*0.5-140:y=ih*0.28+28:w=280:h=11:color=0xffffff@0.76:t=fill:"
                "enable='between(mod(t\\,1.55)\\,0.62\\,0.9)',"
                "drawbox=x=iw*0.5-5:y=ih*0.28-112:w=11:h=280:color=0xffffff@0.76:t=fill:"
                "enable='between(mod(t\\,1.55)\\,0.62\\,0.9)',"
                "drawbox=x=iw*0.28:y=ih*0.45:w=48:h=48:color=0xfff3b0@0.84:t=fill:"
                "enable='between(mod(t\\,0.95)\\,0.38\\,0.62)',"
                "drawbox=x=iw*0.28-82:y=ih*0.45+20:w=212:h=9:color=0xfff3b0@0.82:t=fill:"
                "enable='between(mod(t\\,0.95)\\,0.38\\,0.62)'"
            ),
            "motion": (
                "drawbox=x=0:y=ih-240:w=iw:h=70:color=0xef4444@0.32:t=fill,"
                "drawbox=x=0:y=ih-186:w=iw:h=8:color=0xffd166@0.78:t=fill,"
                "drawbox=x='mod(t*360\\,iw)-160':y=ih-252:w=260:h=6:color=0xfff3b0@0.7:t=fill"
            ),
            "flash": (
                "drawbox=x=0:y=0:w=iw:h=ih:color=0xffd166@0.22:t=fill:"
                "enable='lt(mod(t\\,0.5)\\,0.07)',"
                "drawbox=x=0:y=0:w=iw:h=ih:color=0xef4444@0.12:t=fill:"
                "enable='between(mod(t\\,1.0)\\,0.18\\,0.24)'"
            ),
            "accent": "drawbox=x=0:y=0:w=iw:h=24:color=0xef4444@0.96:t=fill,drawbox=x=0:y=24:w=iw:h=8:color=0xffd166@0.96:t=fill",
            "bass": 294,
            "lead": 588,
            "sparkle": 1175,
            "pulse": 9,
            "bass_volume": 0.22,
            "lead_volume": 0.14,
            "sparkle_volume": 0.1,
        },
        {
            "label": "电影质感版",
            "visual_style": "cinematic_warm",
            "effect_style": "letterbox_fade",
            "bgm_style": "cinematic_rise",
            "eq": "eq=contrast=1.2:saturation=0.92:brightness=-0.015",
            "effect": "vignette=angle=PI/4:mode=backward",
            "motion": "drawbox=x=0:y=ih-112:w=iw:h=112:color=black@0.72:t=fill",
            "flash": "drawbox=x=0:y=0:w=iw:h=ih:color=0xf5d0a9@0.08:t=fill:enable='lt(mod(t\\,1.6)\\,0.08)'",
            "accent": "drawbox=x=0:y=0:w=iw:h=96:color=black@0.82:t=fill",
            "bass": 147,
            "lead": 294,
            "sparkle": 587,
            "pulse": 3,
            "bass_volume": 0.17,
            "lead_volume": 0.075,
            "sparkle_volume": 0.035,
        },
        {
            "label": "动漫像素热血版",
            "visual_style": "anime_pixel",
            "effect_style": "pixel_burst",
            "bgm_style": "hot_blood",
            "eq": "eq=contrast=1.28:saturation=1.75:brightness=0.035",
            "effect": "scale=iw/20:ih/20,scale=iw*20:ih*20:flags=neighbor,drawgrid=width=54:height=54:thickness=4:color=black@0.32",
            "motion": (
                "drawbox=x=0:y=ih*0.18:w=iw:h=22:color=0xffd400@0.82:t=fill:"
                "enable='lt(mod(t\\,0.7)\\,0.22)',"
                "drawbox=x=0:y=ih*0.62:w=iw:h=28:color=0xff315a@0.8:t=fill:"
                "enable='between(mod(t\\,0.7)\\,0.25\\,0.48)',"
                "drawbox=x='iw-mod(t*720\\,iw+360)':y=ih*0.34:w=360:h=14:color=0xffffff@0.9:t=fill,"
                "drawbox=x='mod(t*820\\,iw)-360':y=ih*0.48:w=420:h=16:color=0xffd400@0.72:t=fill"
            ),
            "flash": (
                "drawbox=x=0:y=0:w=iw:h=ih:color=0xff315a@0.16:t=fill:"
                "enable='lt(mod(t\\,0.36)\\,0.055)',"
                "drawbox=x=0:y=0:w=iw:h=ih:color=0xffd400@0.12:t=fill:"
                "enable='between(mod(t\\,0.72)\\,0.18\\,0.24)'"
            ),
            "accent": "drawbox=x=0:y=0:w=24:h=ih:color=0xff315a@0.96:t=fill,drawbox=x=24:y=0:w=10:h=ih:color=0xffd400@0.96:t=fill",
            "bass": 330,
            "lead": 660,
            "sparkle": 1320,
            "pulse": 10,
            "bass_volume": 0.21,
            "lead_volume": 0.14,
            "sparkle_volume": 0.08,
        },
        {
            "label": "季节雪景伤感版",
            "visual_style": "winter_snow",
            "effect_style": "snow_fall",
            "bgm_style": "sad_piano",
            "eq": "eq=contrast=1.06:saturation=0.68:brightness=-0.005,colorchannelmixer=rr=0.9:gg=0.96:bb=1.15",
            "effect": (
                "drawbox=x='mod(t*40+80\\,iw)':y='mod(t*110+40\\,ih)':w=10:h=10:color=white@0.82:t=fill,"
                "drawbox=x='mod(t*55+260\\,iw)':y='mod(t*145+210\\,ih)':w=7:h=7:color=white@0.72:t=fill,"
                "drawbox=x='mod(t*34+520\\,iw)':y='mod(t*95+360\\,ih)':w=12:h=12:color=white@0.78:t=fill,"
                "drawbox=x='mod(t*62+760\\,iw)':y='mod(t*130+560\\,ih)':w=8:h=8:color=white@0.7:t=fill,"
                "drawbox=x='mod(t*48+980\\,iw)':y='mod(t*118+720\\,ih)':w=11:h=11:color=white@0.76:t=fill,"
                "drawbox=x='mod(t*72+130\\,iw)':y='mod(t*180+960\\,ih)':w=14:h=14:color=white@0.82:t=fill,"
                "drawbox=x='mod(t*66+420\\,iw)':y='mod(t*170+1180\\,ih)':w=9:h=9:color=white@0.76:t=fill,"
                "drawbox=x='mod(t*58+860\\,iw)':y='mod(t*160+1420\\,ih)':w=13:h=13:color=white@0.8:t=fill,"
                "drawbox=x='mod(t*46+1040\\,iw)':y='mod(t*125+1640\\,ih)':w=8:h=8:color=white@0.72:t=fill"
            ),
            "motion": (
                "drawbox=x=0:y=0:w=iw:h=ih:color=0x93c5fd@0.22:t=fill,"
                "drawbox=x=0:y=ih-260:w=iw:h=90:color=0x0f172a@0.38:t=fill,"
                "drawbox=x=0:y=ih-174:w=iw:h=4:color=white@0.68:t=fill"
            ),
            "flash": "drawbox=x=0:y=0:w=iw:h=ih:color=white@0.08:t=fill:enable='lt(mod(t\\,1.4)\\,0.1)'",
            "accent": "drawbox=x=0:y=0:w=iw:h=16:color=0x93c5fd@0.82:t=fill",
            "bass": 165,
            "lead": 330,
            "sparkle": 660,
            "pulse": 2,
            "bass_volume": 0.16,
            "lead_volume": 0.085,
            "sparkle_volume": 0.035,
        },
        {
            "label": "动漫弹出版",
            "visual_style": "anime_pop",
            "effect_style": "comic_flash",
            "bgm_style": "anime_upbeat",
            "eq": "eq=contrast=1.24:saturation=1.65:brightness=0.04",
            "effect": "hue=s=1.25",
            "motion": "drawbox=x=80:y=320:w=iw-160:h=8:color=0xff4ecd@0.58:t=fill",
            "flash": "drawbox=x=0:y=0:w=iw:h=ih:color=0x93c5fd@0.14:t=fill:enable='lt(mod(t\\,0.38)\\,0.05)'",
            "accent": "drawbox=x=0:y=ih-24:w=iw:h=24:color=0xff4ecd@0.95:t=fill",
            "bass": 330,
            "lead": 660,
            "sparkle": 1320,
            "pulse": 9,
            "bass_volume": 0.16,
            "lead_volume": 0.12,
            "sparkle_volume": 0.065,
        },
    ]
    visual_style = str(plan.get("visual_style") or "")
    effect_style = str(plan.get("effect_style") or "")
    bgm = plan.get("bgm") if isinstance(plan.get("bgm"), dict) else {}
    bgm_style = str(bgm.get("style") or "")
    for style in styles:
        if visual_style == style["visual_style"] or effect_style == style["effect_style"] or bgm_style == style["bgm_style"]:
            return style
    return styles[variant % len(styles)]


def _bgm_volume(plan: dict) -> float:
    bgm = plan.get("bgm") if isinstance(plan.get("bgm"), dict) else {}
    value = _safe_float(bgm.get("volume"), 0.32)
    return max(0.18, min(value, 0.55))


def _caption_text(plan: dict, style: dict) -> str:
    lines = plan.get("caption_lines")
    if isinstance(lines, list) and lines:
        clean_lines = [str(line).strip() for line in lines if str(line).strip()]
        if clean_lines:
            return " · ".join(clean_lines[:3])
    return f"{style['label']} · AI 已动态选择调色、特效、背景音乐"


def _drawtext(text: str, x: object, y: object, size: int, color: str = "white", enable: Optional[str] = None) -> str:
    safe_text = _escape_drawtext(text[:42])
    font = _escape_drawtext_path(FONT_FILE if Path(FONT_FILE).exists() else "")
    font_part = f"fontfile='{font}':" if font else ""
    enable_part = f":enable='{enable}'" if enable else ""
    return (
        "drawtext="
        f"{font_part}"
        f"text='{safe_text}':"
        f"fontcolor={color}:"
        f"fontsize={size}:"
        f"x={x}:"
        f"y={y}:"
        "line_spacing=12:"
        "box=1:"
        "boxcolor=black@0.22:"
        "boxborderw=14"
        f"{enable_part}"
    )


def _lyric_draw_filters(plan: dict) -> list[str]:
    bgm = plan.get("bgm") if isinstance(plan.get("bgm"), dict) else {}
    segments = bgm.get("lyric_segments") if isinstance(bgm.get("lyric_segments"), list) else []
    if not segments:
        return []
    filters = [
        "drawbox=x=54:y=ih-318:w=iw-108:h=74:color=0x0f172a@0.36:t=fill:"
        "enable='between(t\\,2.0\\,18.5)'"
    ]
    for index, segment in enumerate(segments[:5]):
        if not isinstance(segment, dict):
            continue
        text = str(segment.get("text") or "").strip()
        if not text:
            continue
        start = 2.2 + index * 3.2
        end = start + 3.0
        filters.append(_drawtext(text, "(w-text_w)/2", "h-304", 34, "white", f"between(t\\,{start:.2f}\\,{end:.2f})"))
    return filters


def _caption_segment_draw_filters(plan: dict) -> list[str]:
    segments = plan.get("caption_segments") if isinstance(plan.get("caption_segments"), list) else []
    filters = []
    for segment in segments[:18]:
        if not isinstance(segment, dict):
            continue
        text = str(segment.get("text") or "").strip()
        if not text:
            continue
        start = _safe_float(segment.get("start"), 0)
        end = max(_safe_float(segment.get("end"), start + 2.2), start + 0.4)
        filters.append(_drawtext(text, "(w-text_w)/2", "h-250", 40, "white", f"between(t\\,{start:.2f}\\,{end:.2f})"))
    return filters


def _escape_drawtext(value: str) -> str:
    return (
        value.replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "\\'")
        .replace("[", "\\[")
        .replace("]", "\\]")
        .replace("%", "\\%")
        .replace("\n", " ")
    )


def _escape_drawtext_path(value: str) -> str:
    return value.replace("\\", "\\\\").replace(":", "\\:")
