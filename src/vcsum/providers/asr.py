"""ASR provider interface and optional faster-whisper adapter."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class ASRLine:
    """Single ASR transcript line."""

    start_sec: float
    end_sec: float
    text: str


class ASRProvider(Protocol):
    """ASR provider protocol."""

    name: str

    def run(self, *, audio_path: Path) -> list[ASRLine]:
        """Transcribe audio to timestamped lines."""


class NoneASRProvider:
    """No-op ASR provider."""

    name = "none"

    def run(self, *, audio_path: Path) -> list[ASRLine]:
        _ = audio_path
        return []


class FasterWhisperASRProvider:
    """Optional faster-whisper provider.

    A model path must be provided explicitly to avoid implicit model downloads.
    """

    name = "faster_whisper"

    def __init__(self, model_path: Path | None = None) -> None:
        self.model_path = model_path

    def run(self, *, audio_path: Path) -> list[ASRLine]:
        if self.model_path is None:
            raise RuntimeError(
                "faster-whisper requires explicit model_path to avoid default model downloads."
            )
        try:
            from faster_whisper import WhisperModel  # type: ignore
        except ModuleNotFoundError as exc:
            raise ModuleNotFoundError(
                "faster-whisper provider requires optional `faster-whisper` package."
            ) from exc

        model = WhisperModel(str(self.model_path))
        segments, _ = model.transcribe(str(audio_path))
        lines: list[ASRLine] = []
        for seg in segments:
            lines.append(
                ASRLine(
                    start_sec=float(seg.start),
                    end_sec=float(seg.end),
                    text=str(seg.text).strip(),
                )
            )
        return lines


def get_asr_provider(name: str = "none", *, model_path: Path | None = None) -> ASRProvider:
    """Resolve ASR provider implementation."""
    normalized = name.strip().lower()
    if normalized in {"", "none"}:
        return NoneASRProvider()
    if normalized in {"faster-whisper", "faster_whisper"}:
        return FasterWhisperASRProvider(model_path=model_path)
    raise ValueError(f"Unsupported ASR provider `{name}`. Available: none, faster_whisper.")
