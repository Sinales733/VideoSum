"""Media manifest data models."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MediaStream:
    """Normalized ffprobe stream information."""

    index: int
    codec_type: str | None
    codec_name: str | None
    width: int | None
    height: int | None
    avg_frame_rate: str | None
    r_frame_rate: str | None
    duration_sec: float | None


@dataclass(frozen=True)
class MediaManifest:
    """Normalized media probe result for downstream stages."""

    video_path: str
    file_name: str
    extension: str
    size_bytes: int
    duration_sec: float
    format_name: str | None
    bit_rate: int | None
    video_streams: int
    audio_streams: int
    width: int | None
    height: int | None
    fps: float | None
    streams: list[MediaStream]
