"""Scene segmentation provider extension point."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class SceneRange:
    """Detected scene boundary range."""

    start_sec: float
    end_sec: float


class SceneProvider(Protocol):
    """Scene provider protocol."""

    name: str

    def run(self, *, video_path: Path) -> list[SceneRange]:
        """Detect scene ranges from a video."""


class NoneSceneProvider:
    """No-op scene provider."""

    name = "none"

    def run(self, *, video_path: Path) -> list[SceneRange]:
        _ = video_path
        return []


class PySceneDetectProvider:
    """Optional PySceneDetect-based scene provider."""

    name = "pyscenedetect"

    def __init__(self, threshold: float = 27.0) -> None:
        self.threshold = threshold

    def run(self, *, video_path: Path) -> list[SceneRange]:
        try:
            from scenedetect import ContentDetector, detect  # type: ignore
        except ModuleNotFoundError as exc:
            raise ModuleNotFoundError(
                "Scene strategy `pyscenedetect` requires optional `scenedetect` package."
            ) from exc

        scenes = detect(str(video_path), ContentDetector(threshold=self.threshold))
        scene_ranges: list[SceneRange] = []
        for start, end in scenes:
            scene_ranges.append(
                SceneRange(
                    start_sec=float(start.get_seconds()),
                    end_sec=float(end.get_seconds()),
                )
            )
        return scene_ranges


def get_scene_provider(name: str = "none") -> SceneProvider:
    """Resolve scene provider implementation by name."""
    normalized = name.strip().lower()
    if normalized in {"", "none"}:
        return NoneSceneProvider()
    if normalized in {"pyscenedetect", "scene", "scenedetect"}:
        return PySceneDetectProvider()
    raise ValueError(f"Unsupported scene provider `{name}`. Available: none, pyscenedetect.")
