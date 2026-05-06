from __future__ import annotations

from pathlib import Path

from vcsum.pipeline.segmenter import build_scene_segment_plan
from vcsum.providers.scene import SceneRange, get_scene_provider


def test_none_scene_provider_returns_empty(tmp_path: Path) -> None:
    provider = get_scene_provider("none")
    assert provider.run(video_path=tmp_path / "video.mp4") == []


def test_scene_segment_plan_falls_back_to_fixed_when_no_ranges() -> None:
    plan = build_scene_segment_plan(
        video_path="demo.mp4",
        total_duration_sec=120.0,
        scene_ranges=[],
        fallback_segment_minutes=3,
        min_segment_sec=60,
    )
    assert plan.strategy == "fixed"
    assert len(plan.segments) == 1


def test_scene_segment_plan_uses_ranges() -> None:
    plan = build_scene_segment_plan(
        video_path="demo.mp4",
        total_duration_sec=120.0,
        scene_ranges=[SceneRange(0.0, 40.0), SceneRange(40.0, 120.0)],
        fallback_segment_minutes=3,
        min_segment_sec=10,
    )
    assert plan.strategy == "scene"
    assert len(plan.segments) == 2
