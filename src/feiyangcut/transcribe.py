from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def transcribe_media(
    source_path: str | Path,
    output_path: str | Path,
    *,
    model_name: str = "small",
    language: str = "zh",
    initial_prompt: str | None = None,
) -> Path:
    try:
        import whisper
    except ImportError as exc:
        raise RuntimeError(
            "OpenAI Whisper is not installed. Install with `pip install -e .[whisper]` "
            "or provide an existing word-timestamp JSON file."
        ) from exc

    model = whisper.load_model(model_name)
    result: dict[str, Any] = model.transcribe(
        str(Path(source_path).expanduser().resolve()),
        language=language,
        initial_prompt=initial_prompt,
        word_timestamps=True,
        condition_on_previous_text=False,
        verbose=False,
    )

    words = []
    segments = []
    for segment in result.get("segments", []):
        segment_words = []
        for item in segment.get("words", []):
            word = {
                "start": round(float(item["start"]), 3),
                "end": round(float(item["end"]), 3),
                "word": str(item.get("word", "")).strip(),
                "probability": round(float(item.get("probability", 0.0)), 4),
            }
            if word["word"]:
                words.append(word)
                segment_words.append(word)
        segments.append({
            "start": round(float(segment["start"]), 3),
            "end": round(float(segment["end"]), 3),
            "text": str(segment.get("text", "")).strip(),
            "words": segment_words,
        })

    payload = {
        "version": 1,
        "engine": "openai-whisper",
        "model": model_name,
        "language": result.get("language", language),
        "text": str(result.get("text", "")).strip(),
        "words": words,
        "segments": segments,
        "review": {
            "status": "required",
            "focus": ["proper nouns", "numbers", "English product names", "silence-adjacent words"],
        },
    }
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return destination

