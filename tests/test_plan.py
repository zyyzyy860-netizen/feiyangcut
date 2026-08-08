from feiyangcut.plan import expected_duration, validate_plan


def sample_plan():
    return {
        "version": 1,
        "keeps": [
            {"source_start": 0.0, "source_end": 1.5},
            {"source_start": 2.0, "source_end": 4.0},
        ],
        "captions": {"path": None, "lead_ms": 0},
        "invariants": {"width": 1920, "height": 1080, "fps": 30.0},
    }


def test_expected_duration():
    assert expected_duration(sample_plan()) == 3.5


def test_overlapping_keeps_are_rejected():
    plan = sample_plan()
    plan["keeps"][1]["source_start"] = 1.0
    errors = validate_plan(plan, source_duration=5.0)
    assert any("overlaps" in error for error in errors)

