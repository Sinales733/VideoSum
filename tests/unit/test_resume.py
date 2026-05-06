from __future__ import annotations

from pathlib import Path

from vcsum.pipeline.cache_manager import (
    prepare_run_layout,
    should_skip_segment,
    update_segment_status,
    write_run_manifests,
)


def test_should_skip_segment_with_matching_hash_and_result(tmp_path: Path) -> None:
    layout = prepare_run_layout(tmp_path / "run")
    write_run_manifests(
        run_layout=layout,
        video_manifest={"video_path": "demo.mp4", "duration_sec": 60.0},
        segment_plan={
            "strategy": "fixed",
            "segment_count": 1,
            "segments": [
                {"segment_id": "seg_000001", "start_sec": 0.0, "end_sec": 60.0, "duration_sec": 60.0}
            ],
        },
    )

    result_path = layout.segment_root / "seg_000001" / "segment_result.json"
    result_path.parent.mkdir(parents=True, exist_ok=True)
    result_path.write_text("{}", encoding="utf-8")
    update_segment_status(
        run_layout=layout,
        segment_id="seg_000001",
        status="analyzed",
        input_hash="hash-a",
    )

    assert should_skip_segment(layout, "seg_000001", "hash-a", result_path) is True
    assert should_skip_segment(layout, "seg_000001", "hash-b", result_path) is False
