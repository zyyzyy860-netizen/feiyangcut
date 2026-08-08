import json
from pathlib import Path

import pytest

from feiyangcut.media import find_tool, probe_media, run_tool
from feiyangcut.plan import create_project, load_json, write_json
from feiyangcut.qa import qa_media
from feiyangcut.render import render_plan


def require_ffmpeg():
    try:
        return find_tool("ffmpeg")
    except RuntimeError:
        pytest.skip("ffmpeg is not available")


def test_end_to_end_preserves_geometry_and_fps(tmp_path: Path):
    ffmpeg = require_ffmpeg()
    source = tmp_path / "source.mp4"
    run_tool(
        ffmpeg,
        [
            "-hide_banner",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "testsrc2=size=640x360:rate=24",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=1000:sample_rate=48000",
            "-t",
            "4",
            "-shortest",
            "-c:v",
            "libx264",
            "-preset",
            "ultrafast",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            str(source),
        ],
    )

    project = tmp_path / "edit"
    paths = create_project(source, project, hash_source=False)
    plan = load_json(paths["edit_plan"])
    plan["keeps"] = [
        {"source_start": 0.0, "source_end": 1.25, "reason": "take 1"},
        {"source_start": 2.0, "source_end": 3.5, "reason": "take 2"},
    ]
    write_json(paths["edit_plan"], plan)

    master = project / "master.mp4"
    render_plan(plan, master, preset="ultrafast", crf=18)
    report = qa_media(master, plan, project / "qa-report.json")
    rendered = probe_media(master)

    assert report["status"] != "fail", json.dumps(report, indent=2)
    assert rendered["video"]["width"] == 640
    assert rendered["video"]["height"] == 360
    assert abs(rendered["video"]["fps"] - 24.0) < 0.01
    assert rendered["audio"] is not None

