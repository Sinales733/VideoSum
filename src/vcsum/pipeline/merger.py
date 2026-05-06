"""Deterministic local merge of segment outputs."""

from __future__ import annotations

import json
from pathlib import Path

from .codex_runner import CodexRunRequest, run_codex_exec
from ..utils.json_io import read_json
from ..utils.paths import ensure_directory
from ..utils.prompt_loader import load_prompt_text
from .report_writer import write_json, write_jsonl, write_markdown


class MergeError(RuntimeError):
    """Raised when merge preconditions are not met."""


def _timeline_line(segment: dict) -> str:
    return (
        f"- {segment['segment_id']} [{segment['start_sec']}s - {segment['end_sec']}s] "
        f"status={segment['status']} confidence={segment.get('confidence')}"
    )


def run_local_merge(run_dir: str | Path) -> dict:
    """Merge segment-level outputs into deterministic local artifacts."""
    root = Path(run_dir).resolve()
    plan_path = root / "segment_plan.json"
    if not plan_path.exists():
        raise MergeError(f"Missing segment plan: {plan_path}")

    plan = read_json(plan_path)
    plan_segments = sorted(plan.get("segments", []), key=lambda item: item.get("start_sec", 0))
    if not isinstance(plan_segments, list):
        raise MergeError("segment_plan.json is malformed.")

    merged_segments: list[dict] = []
    missing_segments: list[str] = []
    for item in plan_segments:
        segment_id = str(item.get("segment_id"))
        segment_dir = root / "segments" / segment_id
        result_path = segment_dir / "segment_result.json"

        row = {
            "segment_id": segment_id,
            "start_sec": item.get("start_sec"),
            "end_sec": item.get("end_sec"),
            "duration_sec": item.get("duration_sec"),
            "status": "missing",
            "confidence": None,
            "chapter_title": None,
            "summary": None,
            "result_path": str(result_path),
        }

        if result_path.exists():
            try:
                payload = json.loads(result_path.read_text(encoding="utf-8"))
                if isinstance(payload, dict):
                    row["status"] = "ok"
                    row["confidence"] = payload.get("confidence")
                    row["chapter_title"] = payload.get("chapter_title")
                    row["summary"] = payload.get("summary")
                else:
                    row["status"] = "invalid_json"
            except json.JSONDecodeError:
                row["status"] = "invalid_json"
        else:
            missing_segments.append(segment_id)

        merged_segments.append(row)

    outputs_dir = ensure_directory(root / "outputs")
    timeline_lines = ["# Timeline", ""]
    timeline_lines.extend(_timeline_line(segment) for segment in merged_segments)
    if missing_segments:
        timeline_lines.extend(["", "## Missing Segments"])
        timeline_lines.extend(f"- {segment_id}" for segment_id in missing_segments)
    timeline_md = "\n".join(timeline_lines)

    notes_lines = ["# Merge Notes", ""]
    if missing_segments:
        notes_lines.append("Missing segment results:")
        notes_lines.extend(f"- {segment_id}" for segment_id in missing_segments)
    else:
        notes_lines.append("All planned segments have local result files.")
    notes_md = "\n".join(notes_lines)

    timeline_path = write_markdown(outputs_dir / "timeline.md", timeline_md)
    notes_path = write_markdown(outputs_dir / "notes.md", notes_md)
    segments_jsonl_path = write_jsonl(outputs_dir / "segments.jsonl", merged_segments)
    summary_path = write_json(
        outputs_dir / "merge_summary.json",
        {
            "run_dir": str(root),
            "segment_count": len(merged_segments),
            "missing_segment_count": len(missing_segments),
            "missing_segments": missing_segments,
        },
    )

    return {
        "timeline_path": str(timeline_path),
        "notes_path": str(notes_path),
        "segments_jsonl_path": str(segments_jsonl_path),
        "summary_path": str(summary_path),
        "missing_segments": missing_segments,
    }


def run_optional_codex_merge(
    *,
    run_dir: str | Path,
    codex_bin: str,
    prompt_path: str | Path = Path("prompts/merger.md"),
) -> Path:
    """Optionally generate final_summary.md using Codex based on local merge artifacts."""
    root = Path(run_dir).resolve()
    outputs_dir = ensure_directory(root / "outputs")
    timeline_path = outputs_dir / "timeline.md"
    notes_path = outputs_dir / "notes.md"
    segments_jsonl_path = outputs_dir / "segments.jsonl"
    for required in (timeline_path, notes_path, segments_jsonl_path):
        if not required.exists():
            raise MergeError(f"Missing local merge artifact: {required}")

    prompt_text = load_prompt_text(prompt_path)
    merge_input = (
        "Use the following deterministic local merge artifacts to write final_summary.md.\n\n"
        f"# Timeline\n{timeline_path.read_text(encoding='utf-8')}\n\n"
        f"# Notes\n{notes_path.read_text(encoding='utf-8')}\n\n"
        f"# Segments JSONL\n{segments_jsonl_path.read_text(encoding='utf-8')}\n"
    )
    output_path = outputs_dir / "final_summary.md"
    request = CodexRunRequest(
        codex_bin=codex_bin,
        prompt=prompt_text,
        segment_input_text=merge_input,
        image_paths=[],
        output_schema_path=None,
        output_last_message_path=output_path,
        sandbox="read-only",
        skip_git_repo_check=True,
        workdir=root,
        timeout_sec=600,
    )
    result = run_codex_exec(request)
    if not result.ok:
        raise MergeError(f"Codex merge execution failed: {result.stderr or result.stdout}")
    if not output_path.exists():
        raise MergeError(f"Codex merge did not produce final summary: {output_path}")
    return output_path
