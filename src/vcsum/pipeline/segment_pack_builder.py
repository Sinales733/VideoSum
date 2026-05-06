"""Build per-segment package files for Codex input."""

from __future__ import annotations

from pathlib import Path

from ..models.segment import SegmentItem
from ..pipeline.frame_sampler import SegmentFrameBatch
from ..utils.json_io import write_json_atomic


def _segment_input_markdown(
    *,
    segment: SegmentItem,
    video_manifest: dict,
    frame_batch: SegmentFrameBatch,
) -> str:
    lines = [
        f"# Segment {segment.segment_id}",
        "",
        f"- Video: {video_manifest.get('video_path')}",
        f"- Start (sec): {segment.start_sec}",
        f"- End (sec): {segment.end_sec}",
        f"- Duration (sec): {segment.duration_sec}",
        f"- Frame Count: {frame_batch.frame_count}",
        "",
        "## Frames",
        "",
        "| frame_id | timestamp_sec | relative_path |",
        "| --- | ---: | --- |",
    ]
    for frame in frame_batch.frames:
        lines.append(
            f"| {frame.frame_id} | {frame.timestamp_sec} | {frame.relative_path} |"
        )
    if not frame_batch.frames:
        lines.append("| (none) | - | - |")
    lines.append("")
    return "\n".join(lines)


def build_segment_pack(
    *,
    segment_dir: Path,
    segment: SegmentItem,
    video_manifest: dict,
    frame_batch: SegmentFrameBatch,
) -> tuple[Path, Path]:
    """Write metadata.json and segment_input.md for one segment directory."""
    metadata = {
        "segment_id": segment.segment_id,
        "video_path": video_manifest.get("video_path"),
        "start_sec": segment.start_sec,
        "end_sec": segment.end_sec,
        "duration_sec": segment.duration_sec,
        "frame_count": frame_batch.frame_count,
        "frames": [
            {
                "frame_id": frame.frame_id,
                "timestamp_sec": frame.timestamp_sec,
                "relative_path": frame.relative_path,
            }
            for frame in frame_batch.frames
        ],
    }
    metadata_path = write_json_atomic(segment_dir / "metadata.json", metadata)

    input_md = _segment_input_markdown(
        segment=segment,
        video_manifest=video_manifest,
        frame_batch=frame_batch,
    )
    segment_input_path = (segment_dir / "segment_input.md").resolve()
    segment_input_path.write_text(input_md, encoding="utf-8", newline="\n")
    return metadata_path, segment_input_path
