"""Segment planning models."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SegmentItem:
    """Single fixed-time segment."""

    segment_id: str
    start_sec: float
    end_sec: float
    duration_sec: float


@dataclass(frozen=True)
class SegmentPlan:
    """Video-level segment plan."""

    video_path: str
    strategy: str
    segment_minutes: int
    min_segment_sec: int
    total_duration_sec: float
    segments: list[SegmentItem]
