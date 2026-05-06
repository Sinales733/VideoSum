"""Transcript provider interface and subtitle readers."""

from __future__ import annotations

from dataclasses import dataclass
import re
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class TranscriptLine:
    """Single transcript line with timestamp range."""

    start_sec: float
    end_sec: float
    text: str


class TranscriptProvider(Protocol):
    """Transcript provider protocol."""

    name: str

    def run(self, *, subtitle_path: Path) -> list[TranscriptLine]:
        """Read transcript lines from subtitle file."""


def _parse_timecode(raw: str) -> float:
    normalized = raw.strip().replace(",", ".")
    match = re.match(r"^(\d+):(\d{2}):(\d{2})(\.\d{1,3})?$", normalized)
    if not match:
        raise ValueError(f"Invalid subtitle timecode: {raw}")
    hh = int(match.group(1))
    mm = int(match.group(2))
    ss = int(match.group(3))
    ms = float(match.group(4) or 0.0)
    return hh * 3600 + mm * 60 + ss + ms


def _parse_srt(content: str) -> list[TranscriptLine]:
    blocks = re.split(r"\n\s*\n", content.strip(), flags=re.MULTILINE)
    lines: list[TranscriptLine] = []
    for block in blocks:
        rows = [row.strip() for row in block.splitlines() if row.strip()]
        if len(rows) < 2:
            continue
        time_row = rows[1] if rows[0].isdigit() else rows[0]
        if "-->" not in time_row:
            continue
        left, right = [item.strip() for item in time_row.split("-->", 1)]
        text_rows = rows[2:] if rows[0].isdigit() else rows[1:]
        lines.append(
            TranscriptLine(
                start_sec=_parse_timecode(left),
                end_sec=_parse_timecode(right),
                text=" ".join(text_rows).strip(),
            )
        )
    return lines


def _parse_vtt(content: str) -> list[TranscriptLine]:
    cleaned = content.strip()
    if cleaned.startswith("WEBVTT"):
        cleaned = cleaned[len("WEBVTT") :].strip()
    blocks = re.split(r"\n\s*\n", cleaned, flags=re.MULTILINE)
    lines: list[TranscriptLine] = []
    for block in blocks:
        rows = [row.strip() for row in block.splitlines() if row.strip()]
        if not rows:
            continue
        time_row = rows[0] if "-->" in rows[0] else (rows[1] if len(rows) > 1 and "-->" in rows[1] else "")
        if not time_row:
            continue
        left, right = [item.strip() for item in time_row.split("-->", 1)]
        text_rows = rows[1:] if "-->" in rows[0] else rows[2:]
        lines.append(
            TranscriptLine(
                start_sec=_parse_timecode(left),
                end_sec=_parse_timecode(right),
                text=" ".join(text_rows).strip(),
            )
        )
    return lines


def load_subtitle_file(path: str | Path) -> list[TranscriptLine]:
    """Load `.srt` or `.vtt` subtitle file."""
    target = Path(path).resolve()
    if not target.exists():
        raise FileNotFoundError(f"Subtitle file not found: {target}")
    content = target.read_text(encoding="utf-8")
    suffix = target.suffix.lower()
    if suffix == ".srt":
        return _parse_srt(content)
    if suffix == ".vtt":
        return _parse_vtt(content)
    raise ValueError(f"Unsupported subtitle extension: {target.suffix}")


class NoneTranscriptProvider:
    """No-op transcript provider."""

    name = "none"

    def run(self, *, subtitle_path: Path) -> list[TranscriptLine]:
        _ = subtitle_path
        return []


class SubtitleFileProvider:
    """Subtitle file transcript provider."""

    name = "subtitle_file"

    def run(self, *, subtitle_path: Path) -> list[TranscriptLine]:
        return load_subtitle_file(subtitle_path)


def get_transcript_provider(name: str = "none") -> TranscriptProvider:
    """Resolve transcript provider by name."""
    normalized = name.strip().lower()
    if normalized in {"", "none"}:
        return NoneTranscriptProvider()
    if normalized in {"subtitle", "subtitle_file"}:
        return SubtitleFileProvider()
    raise ValueError(
        f"Unsupported transcript provider `{name}`. Available: none, subtitle_file."
    )
