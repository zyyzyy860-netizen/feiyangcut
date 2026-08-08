from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .captions import write_srt_from_words
from .media import MediaToolError, probe_media
from .plan import create_project, load_json, validate_plan, write_json
from .qa import make_contact_sheet, qa_media
from .render import render_plan, render_summary
from .transcribe import transcribe_media


def print_json(value: object) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="feiyangcut",
        description="Reproducible AI-assisted editing for Chinese talking-head videos.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    inspect_parser = subparsers.add_parser("inspect", help="Probe media without changing it")
    inspect_parser.add_argument("source")
    inspect_parser.add_argument("--output")

    init_parser = subparsers.add_parser("init", help="Create canonical project artifacts")
    init_parser.add_argument("source")
    init_parser.add_argument("--project", required=True)
    init_parser.add_argument("--no-hash", action="store_true")

    validate_parser = subparsers.add_parser("validate-plan", help="Validate edit-plan.json")
    validate_parser.add_argument("plan")

    transcribe_parser = subparsers.add_parser("transcribe", help="Create local word timestamps with Whisper")
    transcribe_parser.add_argument("source")
    transcribe_parser.add_argument("--output", required=True)
    transcribe_parser.add_argument("--model", default="small")
    transcribe_parser.add_argument("--language", default="zh")
    transcribe_parser.add_argument("--initial-prompt")

    caption_parser = subparsers.add_parser("captions", help="Create Chinese SRT from word timestamps")
    caption_parser.add_argument("words")
    caption_parser.add_argument("--output", required=True)
    caption_parser.add_argument(
        "--lead-ms",
        type=int,
        default=0,
        help="Positive values display captions earlier; use only after checking sync.",
    )
    caption_parser.add_argument("--max-chars", type=int, default=15)

    render_parser = subparsers.add_parser("render", help="Render a validated content cut")
    render_parser.add_argument("plan")
    render_parser.add_argument("--output", required=True)
    render_parser.add_argument("--encoder", default="libx264")
    render_parser.add_argument("--crf", type=int, default=16)
    render_parser.add_argument("--preset", default="slow")

    qa_parser = subparsers.add_parser("qa", help="Run invariant and media quality checks")
    qa_parser.add_argument("output")
    qa_parser.add_argument("--plan", required=True)
    qa_parser.add_argument("--report", required=True)
    qa_parser.add_argument("--contact-sheet")

    contact_parser = subparsers.add_parser("contact-sheet", help="Render representative frames")
    contact_parser.add_argument("source")
    contact_parser.add_argument("--output", required=True)
    contact_parser.add_argument("--count", type=int, default=12)
    return parser


def run(args: argparse.Namespace) -> int:
    if args.command == "inspect":
        report = probe_media(args.source)
        if args.output:
            write_json(args.output, report)
        print_json(report)
        return 0

    if args.command == "init":
        paths = create_project(args.source, args.project, hash_source=not args.no_hash)
        print_json({key: str(value) for key, value in paths.items()})
        return 0

    if args.command == "validate-plan":
        plan = load_json(args.plan)
        media = probe_media(plan["source_path"])
        errors = validate_plan(plan, source_duration=media["duration_seconds"])
        print_json({"valid": not errors, "errors": errors, "summary": render_summary(plan)})
        return 0 if not errors else 2

    if args.command == "transcribe":
        path = transcribe_media(
            args.source,
            args.output,
            model_name=args.model,
            language=args.language,
            initial_prompt=args.initial_prompt,
        )
        print(path)
        return 0

    if args.command == "captions":
        path = write_srt_from_words(
            args.words,
            args.output,
            lead_ms=args.lead_ms,
            max_chars_per_line=args.max_chars,
        )
        print(path)
        return 0

    if args.command == "render":
        plan = load_json(args.plan)
        path = render_plan(
            plan,
            args.output,
            encoder=args.encoder,
            crf=args.crf,
            preset=args.preset,
        )
        print(path)
        return 0

    if args.command == "qa":
        plan = load_json(args.plan)
        report = qa_media(
            args.output,
            plan,
            args.report,
            contact_sheet_path=args.contact_sheet,
        )
        print_json(report)
        return 2 if report["status"] == "fail" else 0

    if args.command == "contact-sheet":
        print(make_contact_sheet(args.source, args.output, count=args.count))
        return 0

    raise AssertionError(args.command)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return run(args)
    except (FileNotFoundError, MediaToolError, RuntimeError, ValueError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

