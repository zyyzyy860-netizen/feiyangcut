from __future__ import annotations

from pathlib import Path
from typing import Any

from .media import find_tool, probe_media, run_tool
from .plan import expected_duration, validate_plan


def build_filter_graph(plan: dict[str, Any], *, has_audio: bool) -> tuple[str, str, str | None]:
    video_labels = []
    audio_labels = []
    filters = []

    for index, keep in enumerate(plan["keeps"]):
        start = float(keep["source_start"])
        end = float(keep["source_end"])
        duration = end - start
        video_label = f"v{index}"
        filters.append(f"[0:v]trim=start={start:.6f}:end={end:.6f},setpts=PTS-STARTPTS[{video_label}]")
        video_labels.append(f"[{video_label}]")

        if has_audio:
            audio_label = f"a{index}"
            fade = min(0.012, duration / 8)
            fade_out_start = max(0.0, duration - fade)
            filters.append(
                f"[0:a]atrim=start={start:.6f}:end={end:.6f},asetpts=PTS-STARTPTS,"
                f"afade=t=in:st=0:d={fade:.6f},afade=t=out:st={fade_out_start:.6f}:d={fade:.6f}[{audio_label}]"
            )
            audio_labels.append(f"[{audio_label}]")

    if len(video_labels) == 1:
        return ";".join(filters), video_labels[0], audio_labels[0] if has_audio else None

    if has_audio:
        inputs = "".join(value for pair in zip(video_labels, audio_labels) for value in pair)
        filters.append(f"{inputs}concat=n={len(video_labels)}:v=1:a=1[vout][aout]")
        return ";".join(filters), "[vout]", "[aout]"

    filters.append(f"{''.join(video_labels)}concat=n={len(video_labels)}:v=1:a=0[vout]")
    return ";".join(filters), "[vout]", None


def render_plan(
    plan: dict[str, Any],
    output_path: str | Path,
    *,
    encoder: str = "libx264",
    crf: int = 16,
    preset: str = "slow",
    pixel_format: str = "yuv420p",
) -> Path:
    source = Path(plan["source_path"]).expanduser().resolve()
    media = probe_media(source)
    errors = validate_plan(plan, source_duration=media["duration_seconds"])
    if errors:
        raise ValueError("Invalid edit plan:\n- " + "\n- ".join(errors))

    has_audio = media["audio"] is not None
    filter_graph, video_map, audio_map = build_filter_graph(plan, has_audio=has_audio)
    destination = Path(output_path).expanduser().resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)

    fps = str(plan.get("invariants", {}).get("fps_rational") or media["video"]["fps_rational"])
    ffmpeg = find_tool("ffmpeg")
    args = [
        "-hide_banner",
        "-y",
        "-i",
        str(source),
        "-filter_complex",
        filter_graph,
        "-map",
        video_map,
    ]
    if audio_map:
        args.extend(["-map", audio_map])
    args.extend([
        "-map_metadata",
        "0",
        "-c:v",
        encoder,
    ])
    if encoder == "libx264":
        args.extend(["-preset", preset, "-crf", str(crf)])
    else:
        args.extend(["-preset", "p6", "-cq", str(crf)])
    args.extend([
        "-pix_fmt",
        pixel_format,
        "-fps_mode",
        "cfr",
        "-r",
        fps,
    ])
    if audio_map:
        sample_rate = media["audio"]["sample_rate"] or 48000
        args.extend(["-c:a", "aac", "-b:a", "192k", "-ar", str(sample_rate)])
    else:
        args.append("-an")
    args.extend(["-movflags", "+faststart", str(destination)])

    run_tool(ffmpeg, args)
    if not destination.is_file() or destination.stat().st_size == 0:
        raise RuntimeError(f"Render did not produce a usable file: {destination}")
    return destination


def render_summary(plan: dict[str, Any]) -> dict[str, Any]:
    return {
        "segments": len(plan.get("keeps", [])),
        "cuts": max(0, len(plan.get("keeps", [])) - 1),
        "expected_duration_seconds": expected_duration(plan),
    }

