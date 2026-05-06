"""ffprobe-based media probing."""

from __future__ import annotations

import json
from pathlib import Path

from ..models.media import MediaManifest, MediaStream
from ..utils.paths import resolve_path
from ..utils.subprocesses import run_command

SUPPORTED_EXTENSIONS = {".mp4", ".mkv", ".webm", ".mov"}


class MediaProbeError(RuntimeError):
    """Raised when media probing fails or returns unusable output."""


def _parse_float(raw: object) -> float | None:
    if raw is None:
        return None
    try:
        return float(raw)
    except (TypeError, ValueError):
        return None


def _parse_int(raw: object) -> int | None:
    if raw is None:
        return None
    try:
        return int(raw)
    except (TypeError, ValueError):
        return None


def _fps_from_rate(rate: str | None) -> float | None:
    if not rate:
        return None
    if "/" in rate:
        left, right = rate.split("/", 1)
        try:
            denominator = float(right)
            if denominator == 0:
                return None
            return float(left) / denominator
        except ValueError:
            return None
    try:
        return float(rate)
    except ValueError:
        return None


def _build_manifest(video_path: Path, payload: dict) -> MediaManifest:
    streams_data = payload.get("streams")
    format_data = payload.get("format")
    if not isinstance(streams_data, list) or not isinstance(format_data, dict):
        raise MediaProbeError("ffprobe output missing `streams` or `format` sections.")

    streams: list[MediaStream] = []
    video_stream_count = 0
    audio_stream_count = 0
    first_video_width: int | None = None
    first_video_height: int | None = None
    first_video_fps: float | None = None

    for item in streams_data:
        if not isinstance(item, dict):
            raise MediaProbeError("ffprobe stream item is not an object.")

        codec_type = item.get("codec_type")
        if codec_type == "video":
            video_stream_count += 1
            if first_video_width is None:
                first_video_width = _parse_int(item.get("width"))
            if first_video_height is None:
                first_video_height = _parse_int(item.get("height"))
            if first_video_fps is None:
                first_video_fps = _fps_from_rate(
                    item.get("avg_frame_rate") or item.get("r_frame_rate")
                )
        elif codec_type == "audio":
            audio_stream_count += 1

        streams.append(
            MediaStream(
                index=_parse_int(item.get("index")) or 0,
                codec_type=codec_type if isinstance(codec_type, str) else None,
                codec_name=item.get("codec_name") if isinstance(item.get("codec_name"), str) else None,
                width=_parse_int(item.get("width")),
                height=_parse_int(item.get("height")),
                avg_frame_rate=item.get("avg_frame_rate")
                if isinstance(item.get("avg_frame_rate"), str)
                else None,
                r_frame_rate=item.get("r_frame_rate")
                if isinstance(item.get("r_frame_rate"), str)
                else None,
                duration_sec=_parse_float(item.get("duration")),
            )
        )

    duration_sec = _parse_float(format_data.get("duration"))
    if duration_sec is None or duration_sec <= 0:
        raise MediaProbeError("ffprobe returned invalid media duration.")

    bit_rate = _parse_int(format_data.get("bit_rate"))
    format_name = format_data.get("format_name")
    if format_name is not None and not isinstance(format_name, str):
        format_name = None

    return MediaManifest(
        video_path=str(video_path),
        file_name=video_path.name,
        extension=video_path.suffix.lower().lstrip("."),
        size_bytes=video_path.stat().st_size,
        duration_sec=duration_sec,
        format_name=format_name,
        bit_rate=bit_rate,
        video_streams=video_stream_count,
        audio_streams=audio_stream_count,
        width=first_video_width,
        height=first_video_height,
        fps=first_video_fps,
        streams=streams,
    )


def probe_media(video_path: str | Path) -> MediaManifest:
    """Run ffprobe and parse core metadata."""
    target = resolve_path(video_path)
    if not target.exists() or not target.is_file():
        raise MediaProbeError(f"Input video not found: {target}")
    if target.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise MediaProbeError(
            f"Unsupported extension `{target.suffix}`. Allowed: {sorted(SUPPORTED_EXTENSIONS)}"
        )

    command = [
        "ffprobe",
        "-v",
        "error",
        "-show_format",
        "-show_streams",
        "-print_format",
        "json",
        str(target),
    ]
    result = run_command(command, timeout_sec=60)
    if not result.ok:
        detail = result.error or result.stderr or result.stdout or f"exit={result.returncode}"
        raise MediaProbeError(f"ffprobe execution failed: {detail}")

    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise MediaProbeError(f"ffprobe output was not valid JSON: {exc}") from exc

    if not isinstance(payload, dict):
        raise MediaProbeError("ffprobe output root must be a JSON object.")

    return _build_manifest(video_path=target, payload=payload)


def manifest_to_dict(manifest: MediaManifest) -> dict:
    """Serialize manifest dataclass into plain dict."""
    return {
        "video_path": manifest.video_path,
        "file_name": manifest.file_name,
        "extension": manifest.extension,
        "size_bytes": manifest.size_bytes,
        "duration_sec": manifest.duration_sec,
        "format_name": manifest.format_name,
        "bit_rate": manifest.bit_rate,
        "video_streams": manifest.video_streams,
        "audio_streams": manifest.audio_streams,
        "width": manifest.width,
        "height": manifest.height,
        "fps": manifest.fps,
        "streams": [
            {
                "index": stream.index,
                "codec_type": stream.codec_type,
                "codec_name": stream.codec_name,
                "width": stream.width,
                "height": stream.height,
                "avg_frame_rate": stream.avg_frame_rate,
                "r_frame_rate": stream.r_frame_rate,
                "duration_sec": stream.duration_sec,
            }
            for stream in manifest.streams
        ],
    }
