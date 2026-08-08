from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
from fractions import Fraction
from pathlib import Path
from typing import Any, Iterable


class MediaToolError(RuntimeError):
    pass


def find_tool(name: str) -> str:
    env_name = f"{name.upper()}_BINARY"
    configured = os.environ.get(env_name)
    if configured:
        path = Path(configured).expanduser().resolve()
        if path.exists():
            return str(path)
        raise MediaToolError(f"{env_name} points to a missing file: {path}")

    resolved = shutil.which(name)
    if not resolved:
        raise MediaToolError(
            f"{name} was not found. Install FFmpeg or set {env_name} to its executable."
        )
    wrapper = Path(resolved)
    if os.name == "nt" and wrapper.suffix.lower() in {".cmd", ".bat"}:
        try:
            text = wrapper.read_text(encoding="utf-8", errors="replace")
            match = re.search(r'"%~dp0([^\"]+\.exe)"', text, flags=re.IGNORECASE)
            if match:
                executable = (wrapper.parent / match.group(1)).resolve()
                if executable.is_file():
                    return str(executable)
        except OSError:
            pass
    return resolved


def tool_command(executable: str, args: Iterable[str]) -> list[str]:
    command = [executable, *map(str, args)]
    if os.name == "nt" and executable.lower().endswith((".cmd", ".bat")):
        command_line = f'call "{executable}" {subprocess.list2cmdline(list(map(str, args)))}'
        return ["cmd.exe", "/d", "/s", "/c", command_line]
    return command


def run_tool(
    executable: str,
    args: Iterable[str],
    *,
    check: bool = True,
    capture_output: bool = True,
) -> subprocess.CompletedProcess[str]:
    process = subprocess.run(
        tool_command(executable, args),
        check=False,
        capture_output=capture_output,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if check and process.returncode != 0:
        message = (process.stderr or process.stdout or "unknown media-tool failure").strip()
        raise MediaToolError(message)
    return process


def rational_to_float(value: str | None) -> float:
    if not value or value in {"0/0", "N/A"}:
        return 0.0
    try:
        return float(Fraction(value))
    except (ValueError, ZeroDivisionError):
        return 0.0


def sha256_file(path: Path, block_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while block := handle.read(block_size):
            digest.update(block)
    return digest.hexdigest()


def probe_media(path: str | Path) -> dict[str, Any]:
    source = Path(path).expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(source)

    ffprobe = find_tool("ffprobe")
    process = run_tool(
        ffprobe,
        [
            "-v",
            "error",
            "-show_format",
            "-show_streams",
            "-of",
            "json",
            str(source),
        ],
    )
    raw = json.loads(process.stdout)
    video = next((stream for stream in raw.get("streams", []) if stream.get("codec_type") == "video"), None)
    audio = next((stream for stream in raw.get("streams", []) if stream.get("codec_type") == "audio"), None)
    if not video:
        raise MediaToolError(f"No video stream found in {source}")

    fps_text = video.get("avg_frame_rate") or video.get("r_frame_rate") or "0/0"
    duration = float(video.get("duration") or raw.get("format", {}).get("duration") or 0.0)
    report = {
        "path": str(source),
        "filename": source.name,
        "size_bytes": source.stat().st_size,
        "duration_seconds": round(duration, 6),
        "video": {
            "codec": video.get("codec_name"),
            "profile": video.get("profile"),
            "width": int(video.get("width") or 0),
            "height": int(video.get("height") or 0),
            "fps": round(rational_to_float(fps_text), 6),
            "fps_rational": fps_text,
            "pixel_format": video.get("pix_fmt"),
            "color_space": video.get("color_space"),
            "color_transfer": video.get("color_transfer"),
            "color_primaries": video.get("color_primaries"),
            "rotation": int((video.get("tags") or {}).get("rotate") or 0),
        },
        "audio": None,
        "format": raw.get("format", {}).get("format_name"),
    }
    if audio:
        report["audio"] = {
            "codec": audio.get("codec_name"),
            "sample_rate": int(audio.get("sample_rate") or 0),
            "channels": int(audio.get("channels") or 0),
            "channel_layout": audio.get("channel_layout"),
        }
    return report
