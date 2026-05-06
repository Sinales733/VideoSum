from __future__ import annotations

import json
from pathlib import Path

from vcsum.pipeline.merger import run_local_merge, run_optional_codex_merge
from vcsum.utils.json_io import write_json_atomic


def test_local_merge_orders_timeline_and_reports_missing(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    (run_dir / "segments" / "seg_000001").mkdir(parents=True)
    (run_dir / "segments" / "seg_000002").mkdir(parents=True)

    write_json_atomic(
        run_dir / "segment_plan.json",
        {
            "segments": [
                {"segment_id": "seg_000002", "start_sec": 10.0, "end_sec": 20.0, "duration_sec": 10.0},
                {"segment_id": "seg_000001", "start_sec": 0.0, "end_sec": 10.0, "duration_sec": 10.0},
            ]
        },
    )
    write_json_atomic(
        run_dir / "segments" / "seg_000002" / "segment_result.json",
        {
            "chapter_title": "Second",
            "summary": "Second part",
            "confidence": 0.8,
        },
    )

    outcome = run_local_merge(run_dir)
    timeline = Path(outcome["timeline_path"]).read_text(encoding="utf-8")
    assert timeline.index("seg_000001") < timeline.index("seg_000002")
    assert "Missing Segments" in timeline
    assert "seg_000001" in outcome["missing_segments"]

    jsonl_lines = Path(outcome["segments_jsonl_path"]).read_text(encoding="utf-8").strip().splitlines()
    assert len(jsonl_lines) == 2
    parsed = [json.loads(line) for line in jsonl_lines]
    assert parsed[0]["segment_id"] == "seg_000001"


def test_optional_codex_merge_writes_final_summary(tmp_path: Path, monkeypatch) -> None:
    run_dir = tmp_path / "run"
    (run_dir / "segments" / "seg_000001").mkdir(parents=True)
    write_json_atomic(
        run_dir / "segment_plan.json",
        {"segments": [{"segment_id": "seg_000001", "start_sec": 0.0, "end_sec": 10.0, "duration_sec": 10.0}]},
    )
    write_json_atomic(
        run_dir / "segments" / "seg_000001" / "segment_result.json",
        {"chapter_title": "Only", "summary": "Only segment", "confidence": 0.8},
    )
    run_local_merge(run_dir)

    fake_codex = Path("tests/fixtures/fake_codex.py").resolve()
    monkeypatch.setenv("FAKE_CODEX_MODE", "valid")
    summary_path = run_optional_codex_merge(run_dir=run_dir, codex_bin=str(fake_codex))
    assert summary_path.exists()
