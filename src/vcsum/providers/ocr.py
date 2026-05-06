"""OCR provider extension point."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class OCRLine:
    """Single OCR output line bound to a frame."""

    frame_id: str
    text: str
    confidence: float | None = None


class OCRProvider(Protocol):
    """OCR provider protocol."""

    name: str

    def run(self, *, segment_dir: Path) -> list[OCRLine]:
        """Extract OCR lines for a segment directory."""


class NoneOCRProvider:
    """No-op OCR provider used by default."""

    name = "none"

    def run(self, *, segment_dir: Path) -> list[OCRLine]:
        _ = segment_dir
        return []


class TesseractOCRProvider:
    """Optional pytesseract-backed OCR provider."""

    name = "tesseract"

    def run(self, *, segment_dir: Path) -> list[OCRLine]:
        try:
            import pytesseract  # type: ignore
            from PIL import Image
        except ModuleNotFoundError as exc:
            raise ModuleNotFoundError(
                "Tesseract OCR provider requires optional `pytesseract` and `Pillow`."
            ) from exc

        frames_dir = segment_dir / "frames"
        frame_paths = sorted(list(frames_dir.glob("*.jpg")) + list(frames_dir.glob("*.png")))
        lines: list[OCRLine] = []
        for idx, frame_path in enumerate(frame_paths, start=1):
            with Image.open(frame_path) as image:
                text = pytesseract.image_to_string(image).strip()
            if text:
                lines.append(OCRLine(frame_id=f"ocr_{idx:03d}", text=text, confidence=None))
        return lines


def get_ocr_provider(name: str = "none") -> OCRProvider:
    """Return configured OCR provider implementation."""
    normalized = name.strip().lower()
    if normalized in {"", "none"}:
        return NoneOCRProvider()
    if normalized == "tesseract":
        return TesseractOCRProvider()
    raise ValueError(
        f"Unsupported OCR provider `{name}`. Available: none, tesseract."
    )
