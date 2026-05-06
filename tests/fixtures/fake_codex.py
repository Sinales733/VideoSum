from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
import time


def main() -> int:
    parser = argparse.ArgumentParser(prog="fake_codex", add_help=False)
    parser.add_argument("subcommand")
    parser.add_argument("--sandbox")
    parser.add_argument("--skip-git-repo-check", action="store_true")
    parser.add_argument("--image", action="append", default=[])
    parser.add_argument("--output-schema")
    parser.add_argument("--output-last-message")
    parser.add_argument("prompt", nargs="?")
    args, unknown = parser.parse_known_args()

    if args.subcommand != "exec":
        print("unsupported subcommand", file=sys.stderr)
        return 2
    if unknown:
        print(f"unknown args: {' '.join(unknown)}", file=sys.stderr)
        return 2

    mode = os.environ.get("FAKE_CODEX_MODE", "valid")
    stdin_text = sys.stdin.read()

    if mode == "timeout":
        time.sleep(10)
        return 124
    if mode == "nonzero":
        print("forced failure", file=sys.stderr)
        return 3

    output_path = Path(args.output_last_message) if args.output_last_message else None
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        if mode == "retry_once":
            state_file = Path(os.environ.get("FAKE_CODEX_STATE_FILE", output_path.parent / ".fake_codex_state"))
            if state_file.exists():
                mode = "schema_valid"
            else:
                state_file.parent.mkdir(parents=True, exist_ok=True)
                state_file.write_text("1", encoding="utf-8")
                mode = "invalid_json"

        if mode == "invalid_json":
            output_path.write_text("{invalid", encoding="utf-8")
        elif mode == "schema_invalid":
            payload = {
                "segment_id": "seg_000001",
                "summary": "missing required fields",
                "confidence": 0.7,
                "extra_field": "not allowed"
            }
            output_path.write_text(json.dumps(payload), encoding="utf-8")
        elif mode == "schema_valid":
            payload = {
                "segment_id": "seg_000001",
                "time_range": {
                    "start_sec": 0.0,
                    "end_sec": 1.0,
                    "start_timecode": "00:00:00.000",
                    "end_timecode": "00:00:01.000",
                },
                "chapter_title": "Demo",
                "summary": "Mock segment summary.",
                "key_points": [],
                "visual_observations": [],
                "transcript_observations": [],
                "technical_terms": [],
                "code_or_ui_elements": [],
                "claims": [],
                "action_items": [],
                "uncertainties": [],
                "evidence": [],
                "confidence": 0.7,
            }
            output_path.write_text(json.dumps(payload), encoding="utf-8")
        else:
            payload = {
                "segment_id": "seg_000001",
                "mode": mode,
                "sandbox": args.sandbox,
                "image_count": len(args.image),
                "stdin_len": len(stdin_text),
                "prompt": args.prompt or "",
            }
            output_path.write_text(json.dumps(payload), encoding="utf-8")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
