"""Hashing and lightweight frame-quality helpers."""

from __future__ import annotations

import hashlib
from pathlib import Path

from PIL import Image, ImageStat


def sha256_file(path: str | Path) -> str:
    """Compute SHA-256 for a file."""
    hasher = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def is_low_information_image(path: str | Path, *, variance_threshold: float = 8.0) -> bool:
    """Detect near-empty images using grayscale variance."""
    with Image.open(path) as image:
        grayscale = image.convert("L")
        variance = ImageStat.Stat(grayscale).var[0]
    return variance < variance_threshold
