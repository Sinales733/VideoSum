from __future__ import annotations

from pathlib import Path

from vcsum.pipeline.cache_manager import (
    prepare_run_layout,
    query_run_status,
    update_segment_status,
    write_run_manifests,
)


def test_cache_db_created_and_status_queryable(tmp_path: Path) -> None:
    layout = prepare_run_layout(tmp_path / "run-a")
    assert layout.cache_db_path.exists()

    video_manifest = {
        "video_path": "demo.mp4",
        "duration_sec": 300.0,
    }
    segment_plan = {
        "strategy": "fixed",
        "segment_count": 2,
        "segments": [
            {"segment_id": "seg_000001", "start_sec": 0.0, "end_sec": 180.0, "duration_sec": 180.0},
            {"segment_id": "seg_000002", "start_sec": 180.0, "end_sec": 300.0, "duration_sec": 120.0},
        ],
    }
    write_run_manifests(run_layout=layout, video_manifest=video_manifest, segment_plan=segment_plan)

    summary = query_run_status(layout)
    assert summary.total_segments == 2
    assert summary.statuses.get("planned") == 2

    update_segment_status(run_layout=layout, segment_id="seg_000001", status="packaged", frame_count=3)
    summary = query_run_status(layout)
    assert summary.statuses.get("packaged") == 1
