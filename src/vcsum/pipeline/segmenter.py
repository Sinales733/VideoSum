"""Fixed-time segmentation for MVP."""

from __future__ import annotations

from ..models.segment import SegmentItem, SegmentPlan
from ..providers.scene import SceneRange


class SegmenterError(RuntimeError):
    """Raised when a segment plan cannot be generated."""


def _round_sec(value: float) -> float:
    return round(value, 3)


def _new_segment(segment_index: int, start_sec: float, end_sec: float) -> SegmentItem:
    duration = max(0.0, end_sec - start_sec)
    return SegmentItem(
        segment_id=f"seg_{segment_index:06d}",
        start_sec=_round_sec(start_sec),
        end_sec=_round_sec(end_sec),
        duration_sec=_round_sec(duration),
    )


def build_fixed_segment_plan(
    *,
    video_path: str,
    total_duration_sec: float,
    segment_minutes: int = 3,
    min_segment_sec: int = 60,
) -> SegmentPlan:
    """Build fixed-size segment plan and merge final short tail when needed."""
    if total_duration_sec <= 0:
        raise SegmenterError("total_duration_sec must be > 0.")
    if segment_minutes <= 0:
        raise SegmenterError("segment_minutes must be > 0.")
    if min_segment_sec < 0:
        raise SegmenterError("min_segment_sec must be >= 0.")

    window_sec = float(segment_minutes * 60)
    segments: list[SegmentItem] = []
    cursor = 0.0
    segment_index = 1
    while cursor < total_duration_sec:
        segment_end = min(cursor + window_sec, total_duration_sec)
        segments.append(_new_segment(segment_index, cursor, segment_end))
        cursor = segment_end
        segment_index += 1

    if len(segments) >= 2 and segments[-1].duration_sec < float(min_segment_sec):
        merged = _new_segment(
            len(segments) - 1,
            segments[-2].start_sec,
            segments[-1].end_sec,
        )
        segments = [*segments[:-2], merged]

    return SegmentPlan(
        video_path=video_path,
        strategy="fixed",
        segment_minutes=segment_minutes,
        min_segment_sec=min_segment_sec,
        total_duration_sec=_round_sec(total_duration_sec),
        segments=segments,
    )


def segment_plan_to_dict(plan: SegmentPlan) -> dict:
    """Serialize segment plan dataclass into plain dict."""
    return {
        "video_path": plan.video_path,
        "strategy": plan.strategy,
        "segment_minutes": plan.segment_minutes,
        "min_segment_sec": plan.min_segment_sec,
        "total_duration_sec": plan.total_duration_sec,
        "segment_count": len(plan.segments),
        "segments": [
            {
                "segment_id": segment.segment_id,
                "start_sec": segment.start_sec,
                "end_sec": segment.end_sec,
                "duration_sec": segment.duration_sec,
            }
            for segment in plan.segments
        ],
    }


def build_scene_segment_plan(
    *,
    video_path: str,
    total_duration_sec: float,
    scene_ranges: list[SceneRange],
    fallback_segment_minutes: int = 3,
    min_segment_sec: int = 60,
) -> SegmentPlan:
    """Build plan from scene ranges, fallback to fixed when no scene ranges exist."""
    if not scene_ranges:
        return build_fixed_segment_plan(
            video_path=video_path,
            total_duration_sec=total_duration_sec,
            segment_minutes=fallback_segment_minutes,
            min_segment_sec=min_segment_sec,
        )

    normalized: list[SegmentItem] = []
    for idx, item in enumerate(scene_ranges, start=1):
        start = max(0.0, float(item.start_sec))
        end = min(total_duration_sec, float(item.end_sec))
        if end <= start:
            continue
        normalized.append(_new_segment(idx, start, end))

    if not normalized:
        return build_fixed_segment_plan(
            video_path=video_path,
            total_duration_sec=total_duration_sec,
            segment_minutes=fallback_segment_minutes,
            min_segment_sec=min_segment_sec,
        )

    if len(normalized) >= 2 and normalized[-1].duration_sec < float(min_segment_sec):
        merged = _new_segment(len(normalized) - 1, normalized[-2].start_sec, normalized[-1].end_sec)
        normalized = [*normalized[:-2], merged]

    # Reindex for stable ids after filtering/merge.
    reindexed = [
        _new_segment(idx, item.start_sec, item.end_sec) for idx, item in enumerate(normalized, start=1)
    ]
    return SegmentPlan(
        video_path=video_path,
        strategy="scene",
        segment_minutes=fallback_segment_minutes,
        min_segment_sec=min_segment_sec,
        total_duration_sec=_round_sec(total_duration_sec),
        segments=reindexed,
    )
