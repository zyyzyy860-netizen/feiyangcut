from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

from .media import find_tool, probe_media, run_tool
from .plan import expected_duration, write_json


BLACK_RE = re.compile(r"black_start:(?P<start>[0-9.]+)\s+black_end:(?P<end>[0-9.]+)\s+black_duration:(?P<duration>[0-9.]+)")
FREEZE_RE = re.compile(r"freeze_(?P<kind>start|end):\s*(?P<value>[0-9.]+)")
SILENCE_RE = re.compile(r"silence_(?P<kind>start|end):\s*(?P<value>[0-9.]+)")


def _filter_scan(path: Path, filter_name: str) -> str:
    ffmpeg = find_tool("ffmpeg")
    result = run_tool(
        ffmpeg,
        ["-hide_banner", "-i", str(path), "-vf", filter_name, "-an", "-f", "null", "-"],
        check=False,
    )
    return (result.stderr or "") + "\n" + (result.stdout or "")


def _audio_scan(path: Path, filter_name: str) -> str:
    ffmpeg = find_tool("ffmpeg")
    result = run_tool(
        ffmpeg,
        ["-hide_banner", "-i", str(path), "-vn", "-af", filter_name, "-f", "null", "-"],
        check=False,
    )
    return (result.stderr or "") + "\n" + (result.stdout or "")


def detect_black(path: Path) -> list[dict[str, float]]:
    text = _filter_scan(path, "blackdetect=d=0.20:pix_th=0.10")
    return [
        {key: float(value) for key, value in match.groupdict().items()}
        for match in BLACK_RE.finditer(text)
    ]


def detect_freeze(path: Path) -> list[dict[str, float | None]]:
    text = _filter_scan(path, "freezedetect=n=-50dB:d=0.50")
    events = []
    current: dict[str, float | None] | None = None
    for match in FREEZE_RE.finditer(text):
        kind, value = match.group("kind"), float(match.group("value"))
        if kind == "start":
            current = {"start": value, "end": None}
            events.append(current)
        elif current is not None:
            current["end"] = value
    return events


def detect_silence(path: Path) -> list[dict[str, float | None]]:
    text = _audio_scan(path, "silencedetect=noise=-45dB:d=1.50")
    events = []
    current: dict[str, float | None] | None = None
    for match in SILENCE_RE.finditer(text):
        kind, value = match.group("kind"), float(match.group("value"))
        if kind == "start":
            current = {"start": value, "end": None}
            events.append(current)
        elif current is not None:
            current["end"] = value
    return events


def measure_loudness(path: Path) -> dict[str, float] | None:
    text = _audio_scan(path, "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json")
    matches = re.findall(r"\{\s*\"input_i\".*?\}", text, flags=re.DOTALL)
    if not matches:
        return None
    raw = json.loads(matches[-1])
    keys = ("input_i", "input_tp", "input_lra", "input_thresh")
    return {key: float(raw[key]) for key in keys if raw.get(key) not in (None, "-inf", "inf")}


def make_contact_sheet(path: str | Path, output_path: str | Path, *, count: int = 12) -> Path:
    source = Path(path).expanduser().resolve()
    destination = Path(output_path).expanduser().resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    media = probe_media(source)
    duration = max(media["duration_seconds"], 0.1)
    columns = 4
    rows = math.ceil(count / columns)
    sample_fps = count / duration
    ffmpeg = find_tool("ffmpeg")
    run_tool(
        ffmpeg,
        [
            "-hide_banner",
            "-y",
            "-i",
            str(source),
            "-vf",
            f"fps={sample_fps:.8f},scale=480:-2:flags=lanczos,tile={columns}x{rows}:padding=8:margin=8",
            "-frames:v",
            "1",
            "-q:v",
            "2",
            str(destination),
        ],
    )
    return destination


def qa_media(
    output_path: str | Path,
    plan: dict[str, Any],
    report_path: str | Path,
    *,
    contact_sheet_path: str | Path | None = None,
) -> dict[str, Any]:
    output = Path(output_path).expanduser().resolve()
    media = probe_media(output)
    expected = expected_duration(plan)
    invariants = plan.get("invariants", {})
    violations: list[str] = []
    warnings: list[str] = []

    if media["video"]["width"] != int(invariants.get("width", 0)):
        violations.append("output width differs from the locked source width")
    if media["video"]["height"] != int(invariants.get("height", 0)):
        violations.append("output height differs from the locked source height")
    if abs(media["video"]["fps"] - float(invariants.get("fps", 0))) > 0.01:
        violations.append("output frame rate differs from the locked source frame rate")
    tolerance = max(0.15, 2 / max(media["video"]["fps"], 1))
    if abs(media["duration_seconds"] - expected) > tolerance:
        violations.append(
            f"output duration drift is too large: expected {expected:.3f}s, got {media['duration_seconds']:.3f}s"
        )
    if invariants.get("audio_required") and media["audio"] is None:
        violations.append("output is missing the required audio stream")

    black = detect_black(output)
    freeze = detect_freeze(output)
    silence = detect_silence(output) if media["audio"] else []
    loudness = measure_loudness(output) if media["audio"] else None
    if black:
        warnings.append(f"detected {len(black)} black interval(s); review whether they are intentional")
    if freeze:
        warnings.append(f"detected {len(freeze)} freeze interval(s); review the listed times")
    if silence:
        warnings.append(f"detected {len(silence)} silence interval(s) longer than 1.5 seconds")
    if loudness:
        if loudness.get("input_tp", -99) > -0.1:
            violations.append("true peak is too close to or above clipping")
        integrated = loudness.get("input_i")
        if integrated is not None and not -18.5 <= integrated <= -13.5:
            warnings.append(f"integrated loudness is {integrated:.1f} LUFS; review against the delivery target")

    if contact_sheet_path:
        make_contact_sheet(output, contact_sheet_path)

    status = "fail" if violations else ("warn" if warnings else "pass")
    report = {
        "version": 1,
        "status": status,
        "output": media,
        "expected": {
            "duration_seconds": expected,
            "width": invariants.get("width"),
            "height": invariants.get("height"),
            "fps": invariants.get("fps"),
            "audio_required": invariants.get("audio_required"),
        },
        "violations": violations,
        "warnings": warnings,
        "analysis": {
            "black_intervals": black,
            "freeze_intervals": freeze,
            "silence_intervals": silence,
            "loudness": loudness,
        },
    }
    write_json(report_path, report)
    return report

