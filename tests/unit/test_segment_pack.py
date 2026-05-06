from __future__ import annotations

from pathlib import Path

from vcsum.models.segment import SegmentItem
from vcsum.pipeline.frame_sampler import FrameCandidate, SegmentFrameBatch
from vcsum.pipeline.segment_pack_builder import build_segment_pack
from vcsum.utils.json_io import read_json


def test_build_segment_pack_writes_metadata_and_markdown(tmp_path: Path) -> None:
    segment = SegmentItem(
        segment_id="seg_000001",
        start_sec=0.0,
        end_sec=10.0,
        duration_sec=10.0,
    )
    batch = SegmentFrameBatch(
        segment_id="seg_000001",
        frame_count=1,
        frames=[
            FrameCandidate(
                frame_id="seg_000001_frame_001",
                timestamp_sec=5.0,
                relative_path="frames\\frame_001.jpg",
            )
        ],
    )
    segment_dir = tmp_path / "segments" / "seg_000001"
    segment_dir.mkdir(parents=True)

    metadata_path, input_path = build_segment_pack(
        segment_dir=segment_dir,
        segment=segment,
        video_manifest={"video_path": "demo.mp4"},
        frame_batch=batch,
    )

    metadata = read_json(metadata_path)
    assert metadata["segment_id"] == "seg_000001"
    assert metadata["frames"][0]["frame_id"] == "seg_000001_frame_001"

    content = input_path.read_text(encoding="utf-8")
    assert "Segment seg_000001" in content
    assert "seg_000001_frame_001" in content
