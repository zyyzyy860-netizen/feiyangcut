from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .media import probe_media, sha256_file


PLAN_VERSION = 1


def write_json(path: str | Path, value: Any) -> Path:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return destination


def load_json(path: str | Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def create_project(source_path: str | Path, project_dir: str | Path, *, hash_source: bool = True) -> dict[str, Path]:
    source = Path(source_path).expanduser().resolve()
    project = Path(project_dir).expanduser().resolve()
    project.mkdir(parents=True, exist_ok=True)

    media = probe_media(source)
    source_manifest = {
        "version": 1,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "sources": [
            {
                "source_id": "primary",
                "path": str(source),
                "role": "talking_head",
                "provenance": "user_provided",
                "permission": "user_owned_or_authorized",
                "sha256": sha256_file(source) if hash_source else None,
            }
        ],
    }
    duration = media["duration_seconds"]
    plan = {
        "version": PLAN_VERSION,
        "source_id": "primary",
        "source_path": str(source),
        "strategy": {
            "summary": "Initial full-length reversible cut. Review transcript before removing content.",
            "language": "zh",
            "human_review_required": True,
        },
        "keeps": [{"source_start": 0.0, "source_end": duration, "reason": "initial full source"}],
        "captions": {"path": None, "lead_ms": 0},
        "overlays": [],
        "audio": {"normalize": False, "target_lufs": -16.0, "true_peak_dbtp": -1.5},
        "invariants": {
            "width": media["video"]["width"],
            "height": media["video"]["height"],
            "fps": media["video"]["fps"],
            "fps_rational": media["video"]["fps_rational"],
            "audio_required": media["audio"] is not None,
            "preserve_source_geometry": True,
            "preserve_source_fps": True,
        },
    }

    paths = {
        "source_manifest": write_json(project / "source-manifest.json", source_manifest),
        "media_report": write_json(project / "media-report.json", media),
        "edit_plan": write_json(project / "edit-plan.json", plan),
    }
    return paths


def expected_duration(plan: dict[str, Any]) -> float:
    return round(sum(float(item["source_end"]) - float(item["source_start"]) for item in plan.get("keeps", [])), 6)


def validate_plan(plan: dict[str, Any], source_duration: float | None = None) -> list[str]:
    errors: list[str] = []
    if plan.get("version") != PLAN_VERSION:
        errors.append(f"unsupported plan version: {plan.get('version')!r}")

    keeps = plan.get("keeps")
    if not isinstance(keeps, list) or not keeps:
        errors.append("keeps must be a non-empty list")
        return errors

    previous_end = -1.0
    for index, item in enumerate(keeps):
        try:
            start = float(item["source_start"])
            end = float(item["source_end"])
        except (KeyError, TypeError, ValueError):
            errors.append(f"keeps[{index}] must contain numeric source_start/source_end")
            continue
        if start < 0:
            errors.append(f"keeps[{index}] starts before zero")
        if end <= start:
            errors.append(f"keeps[{index}] has a non-positive duration")
        if start < previous_end - 1e-6:
            errors.append(f"keeps[{index}] overlaps or is out of order")
        if source_duration is not None and end > source_duration + 0.05:
            errors.append(f"keeps[{index}] ends after the source duration")
        previous_end = max(previous_end, end)

    captions = plan.get("captions", {})
    if not isinstance(captions, dict):
        errors.append("captions must be an object")
    elif not isinstance(captions.get("lead_ms", 0), (int, float)):
        errors.append("captions.lead_ms must be numeric")

    invariants = plan.get("invariants", {})
    for key in ("width", "height", "fps"):
        if key not in invariants:
            errors.append(f"invariants.{key} is required")
    return errors

