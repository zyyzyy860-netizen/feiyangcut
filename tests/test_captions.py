import json

from feiyangcut.captions import write_srt_from_words


def test_positive_lead_displays_caption_earlier(tmp_path):
    words = {
        "words": [
            {"start": 1.0, "end": 1.3, "word": "AI"},
            {"start": 1.31, "end": 1.6, "word": "剪辑"},
            {"start": 1.61, "end": 1.9, "word": "开始。"},
        ]
    }
    source = tmp_path / "words.json"
    source.write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
    output = tmp_path / "captions.srt"

    write_srt_from_words(source, output, lead_ms=120)

    text = output.read_text(encoding="utf-8-sig")
    assert "00:00:00,880 --> 00:00:01,780" in text
    assert "AI剪辑开始。" in text

