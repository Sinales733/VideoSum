"""Unified error classification for user-facing CLI messages."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ClassifiedError:
    """Normalized error payload."""

    code: str
    message: str
    detail: str | None = None

    def render(self) -> str:
        if self.detail:
            return f"[{self.code}] {self.message}: {self.detail}"
        return f"[{self.code}] {self.message}"


def classify_error(text: str) -> ClassifiedError:
    """Classify a raw error text into stable user-facing buckets."""
    lowered = text.lower()
    if "ffmpeg" in lowered and ("not found" in lowered or "cannot find" in lowered):
        return ClassifiedError("ffmpeg_missing", "FFmpeg executable not found", text)
    if "ffprobe" in lowered and ("failed" in lowered or "not valid json" in lowered):
        return ClassifiedError("ffprobe_failure", "FFprobe probing failed", text)
    if "no frame images found" in lowered:
        return ClassifiedError("no_frames", "No frame images were found for this segment", text)
    if "timed out" in lowered and "codex" in lowered:
        return ClassifiedError("codex_timeout", "Codex execution timed out", text)
    if "validation_failed" in lowered or "segment result invalid" in lowered:
        return ClassifiedError("validation_failure", "Segment result failed schema validation", text)
    if "modulenotfounderror" in lowered or "no module named" in lowered:
        return ClassifiedError("optional_dependency_missing", "Optional dependency is missing", text)
    if "cannot find the path specified" in lowered or "can't open file" in lowered:
        return ClassifiedError("windows_path_quoting", "Windows path or quoting issue detected", text)
    return ClassifiedError("unknown_error", "Unhandled pipeline error", text)
