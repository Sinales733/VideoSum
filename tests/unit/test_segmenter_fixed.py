from __future__ import annotations

from vcsum.pipeline.segmenter import build_fixed_segment_plan


def test_fixed_segmenter_single_segment_for_short_video() -> None:
    plan = build_fixed_segment_plan(
        video_path="short.mp4",
        total_duration_sec=30.0,
        segment_minutes=3,
        min_segment_sec=60,
    )
    assert len(plan.segments) == 1
    assert plan.segments[0].start_sec == 0.0
    assert plan.segments[0].end_sec == 30.0


def test_fixed_segmenter_five_minutes_creates_two_segments() -> None:
    plan = build_fixed_segment_plan(
        video_path="five_minutes.mp4",
        total_duration_sec=300.0,
        segment_minutes=3,
        min_segment_sec=60,
    )
    assert len(plan.segments) == 2
    assert plan.segments[0].duration_sec == 180.0
    assert plan.segments[1].duration_sec == 120.0


def test_fixed_segmenter_merges_short_tail_segment() -> None:
    plan = build_fixed_segment_plan(
        video_path="short_tail.mp4",
        total_duration_sec=190.0,
        segment_minutes=3,
        min_segment_sec=60,
    )
    assert len(plan.segments) == 1
    assert plan.segments[0].duration_sec == 190.0
