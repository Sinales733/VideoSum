from __future__ import annotations

from pathlib import Path

import pytest

from vcsum.providers.ocr import get_ocr_provider


def test_none_ocr_provider_returns_empty_lines(tmp_path: Path) -> None:
    provider = get_ocr_provider("none")
    lines = provider.run(segment_dir=tmp_path)
    assert lines == []


def test_unknown_ocr_provider_raises() -> None:
    with pytest.raises(ValueError):
        get_ocr_provider("paddleocr")


def test_tesseract_provider_is_optional_extension() -> None:
    provider = get_ocr_provider("tesseract")
    assert provider.name == "tesseract"
