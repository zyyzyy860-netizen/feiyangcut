from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


SENTENCE_END = re.compile(r"[。！？!?；;]$")
ASCII_WORD = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+/#-]*$")


def load_words(path: str | Path) -> list[dict[str, Any]]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    words = payload.get("words")
    if words is None:
        words = []
        for segment in payload.get("segments", []):
            words.extend(segment.get("words", []))
    normalized = []
    for item in words:
        text = str(item.get("word", item.get("text", ""))).strip()
        if not text:
            continue
        normalized.append({
            "start": float(item["start"]),
            "end": float(item["end"]),
            "word": text,
        })
    normalized.sort(key=lambda item: (item["start"], item["end"]))
    return normalized


def join_tokens(tokens: list[str]) -> str:
    output = ""
    previous = ""
    for token in tokens:
        needs_space = bool(output) and ASCII_WORD.match(token) and ASCII_WORD.match(previous)
        output += (" " if needs_space else "") + token
        previous = token
    return output.strip()


def visible_length(text: str) -> int:
    return len(re.sub(r"\s+", "", text))


def group_words(
    words: list[dict[str, Any]],
    *,
    max_chars_per_line: int = 15,
    max_lines: int = 2,
    max_duration: float = 2.8,
    gap_break: float = 0.45,
) -> list[dict[str, Any]]:
    if not words:
        return []

    max_chars = max_chars_per_line * max_lines
    groups: list[list[dict[str, Any]]] = []
    current: list[dict[str, Any]] = []

    for word in words:
        if current:
            candidate = join_tokens([item["word"] for item in current] + [word["word"]])
            gap = word["start"] - current[-1]["end"]
            duration = word["end"] - current[0]["start"]
            if visible_length(candidate) > max_chars or duration > max_duration or gap > gap_break:
                groups.append(current)
                current = []

        current.append(word)
        if SENTENCE_END.search(word["word"]) and visible_length(join_tokens([item["word"] for item in current])) >= 5:
            groups.append(current)
            current = []

    if current:
        groups.append(current)

    captions = []
    for group in groups:
        text = join_tokens([item["word"] for item in group])
        captions.append({"start": group[0]["start"], "end": group[-1]["end"], "text": text})
    return captions


def split_two_lines(text: str, max_chars_per_line: int = 15) -> str:
    if visible_length(text) <= max_chars_per_line:
        return text

    target = visible_length(text) / 2
    candidates = []
    for index in range(1, len(text)):
        left, right = text[:index].rstrip(), text[index:].lstrip()
        if not left or not right:
            continue
        left_len, right_len = visible_length(left), visible_length(right)
        overflow = max(0, left_len - max_chars_per_line) + max(0, right_len - max_chars_per_line)
        punctuation_bonus = -2 if text[index - 1] in "，、：；," else 0
        candidates.append((overflow * 100 + abs(left_len - target) + punctuation_bonus, left, right))
    _, left, right = min(candidates, key=lambda item: item[0])
    return f"{left}\n{right}"


def srt_timestamp(seconds: float) -> str:
    milliseconds = max(0, int(round(seconds * 1000)))
    hours, remainder = divmod(milliseconds, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    secs, millis = divmod(remainder, 1_000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def render_srt(
    captions: list[dict[str, Any]],
    *,
    lead_ms: int = 0,
    max_chars_per_line: int = 15,
) -> str:
    lead_seconds = lead_ms / 1000.0
    blocks = []
    for index, caption in enumerate(captions, start=1):
        start = max(0.0, float(caption["start"]) - lead_seconds)
        end = max(start + 0.12, float(caption["end"]) - lead_seconds)
        text = split_two_lines(str(caption["text"]), max_chars_per_line=max_chars_per_line)
        blocks.append(f"{index}\n{srt_timestamp(start)} --> {srt_timestamp(end)}\n{text}")
    return "\n\n".join(blocks) + ("\n" if blocks else "")


def write_srt_from_words(
    words_path: str | Path,
    output_path: str | Path,
    *,
    lead_ms: int = 0,
    max_chars_per_line: int = 15,
) -> Path:
    words = load_words(words_path)
    captions = group_words(words, max_chars_per_line=max_chars_per_line)
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        render_srt(captions, lead_ms=lead_ms, max_chars_per_line=max_chars_per_line),
        encoding="utf-8-sig",
    )
    return destination

