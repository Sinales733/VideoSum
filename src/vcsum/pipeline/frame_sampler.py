"""Frame extraction per segment using ffmpeg."""

from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path

from ..models.segment import SegmentItem
from ..utils.hashing import is_low_information_image, sha256_file
from ..utils.images import enforce_image_policy
from ..utils.paths import ensure_directory
from ..utils.subprocesses import CommandResult, run_command


@dataclass(frozen=True)
class FrameCandidate:
    """Single extracted or planned frame candidate."""

    frame_id: str
    timestamp_sec: float
    relative_path: str


@dataclass(frozen=True)
class SegmentFrameBatch:
    """Frame extraction output for one segment."""

    segment_id: str
    frame_count: int
    frames: list[FrameCandidate]
    error_kind: str | None = None
    error_detail: str | None = None


class FrameSamplerError(RuntimeError):
    """Raised when frame extraction fails."""

    def __init__(self, kind: str, message: str) -> None:
        super().__init__(message)
        self.kind = kind


def _classify_ffmpeg_error(result: CommandResult) -> tuple[str, str]:
    detail = result.error or result.stderr or result.stdout or f"exit={result.returncode}"
    lowered = detail.lower()
    if result.returncode == 124:
        return "timeout", detail
    if result.error and "cannot find the file" in lowered:
        return "ffmpeg_missing", detail
    if "invalid data found" in lowered:
        return "invalid_input", detail
    if "no such file or directory" in lowered:
        return "path_not_found", detail
    return "ffmpeg_failed", detail


def _round_sec(value: float) -> float:
    return round(value, 3)


def plan_frame_timestamps(
    *,
    start_sec: float,
    end_sec: float,
    max_frames: int,
    frame_interval_sec: int = 15,
) -> list[float]:
    """Plan frame timestamps inside a segment."""
    duration = max(0.0, end_sec - start_sec)
    if duration <= 0:
        return [_round_sec(start_sec)]
    desired = max(1, math.ceil(duration / max(1, frame_interval_sec)))
    count = max(1, min(max_frames, desired))
    step = duration / count
    timestamps = [start_sec + (step * (idx + 0.5)) for idx in range(count)]
    return [_round_sec(value) for value in timestamps]


def sample_segment_frames(
    *,
    video_path: Path,
    segment: SegmentItem,
    segment_dir: Path,
    max_frames: int,
    frame_interval_sec: int = 15,
    long_edge: int = 1920,
    image_format: str = "jpg",
    jpeg_quality: int = 92,
    dry_run: bool = False,
) -> SegmentFrameBatch:
    """Extract or plan frames for one segment."""
    frames_dir = ensure_directory(segment_dir / "frames")
    timestamps = plan_frame_timestamps(
        start_sec=segment.start_sec,
        end_sec=segment.end_sec,
        max_frames=max_frames,
        frame_interval_sec=frame_interval_sec,
    )

    frames: list[FrameCandidate] = []
    for idx, timestamp in enumerate(timestamps, start=1):
        frame_name = f"frame_{idx:03d}.jpg"
        frame_path = frames_dir / frame_name
        rel_path = str(frame_path.relative_to(segment_dir))
        candidate = FrameCandidate(
            frame_id=f"{segment.segment_id}_frame_{idx:03d}",
            timestamp_sec=timestamp,
            relative_path=rel_path,
        )
        frames.append(candidate)
        if dry_run:
            continue

        command = [
            "ffmpeg",
            "-y",
            "-ss",
            f"{timestamp:.3f}",
            "-i",
            str(video_path),
            "-frames:v",
            "1",
            "-q:v",
            "2",
            str(frame_path),
        ]
        result = run_command(command, timeout_sec=120)
        if not result.ok:
            kind, detail = _classify_ffmpeg_error(result)
            return SegmentFrameBatch(
                segment_id=segment.segment_id,
                frame_count=len(frames),
                frames=frames,
                error_kind=kind,
                error_detail=detail,
            )
        try:
            enforce_image_policy(
                frame_path,
                long_edge=long_edge,
                image_format=image_format,
                jpeg_quality=jpeg_quality,
            )
        except Exception as exc:
            return SegmentFrameBatch(
                segment_id=segment.segment_id,
                frame_count=len(frames),
                frames=frames,
                error_kind="image_policy_failed",
                error_detail=str(exc),
            )

    if not dry_run:
        try:
            frames = _dedupe_extracted_frames(segment_dir=segment_dir, frames=frames)
        except Exception as exc:
            return SegmentFrameBatch(
                segment_id=segment.segment_id,
                frame_count=len(frames),
                frames=frames,
                error_kind="frame_dedupe_failed",
                error_detail=str(exc),
            )

    return SegmentFrameBatch(
        segment_id=segment.segment_id,
        frame_count=len(frames),
        frames=frames,
    )


def frame_batch_to_dict(batch: SegmentFrameBatch) -> dict:
    """Serialize batch to dictionary."""
    return {
        "segment_id": batch.segment_id,
        "frame_count": batch.frame_count,
        "error_kind": batch.error_kind,
        "error_detail": batch.error_detail,
        "frames": [
            {
                "frame_id": frame.frame_id,
                "timestamp_sec": frame.timestamp_sec,
                "relative_path": frame.relative_path,
            }
            for frame in batch.frames
        ],
    }


def _dedupe_extracted_frames(
    *,
    segment_dir: Path,
    frames: list[FrameCandidate],
) -> list[FrameCandidate]:
    """Drop duplicate or low-information frames using simple MVP rules."""
    if not frames:
        return frames

    kept: list[FrameCandidate] = []
    seen_hashes: set[str] = set()

    for candidate in frames:
        absolute_path = segment_dir / candidate.relative_path
        file_hash = sha256_file(absolute_path)
        if not kept:
            kept.append(candidate)
            seen_hashes.add(file_hash)
            continue

        if is_low_information_image(absolute_path):
            absolute_path.unlink(missing_ok=True)
            continue

        if file_hash in seen_hashes:
            absolute_path.unlink(missing_ok=True)
            continue

        kept.append(candidate)
        seen_hashes.add(file_hash)

    return kept
