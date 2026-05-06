"""Image post-processing utilities."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PIL import Image


@dataclass(frozen=True)
class ImagePolicyResult:
    """Result metadata after image policy enforcement."""

    path: Path
    width: int
    height: int
    resized: bool


def _target_size(width: int, height: int, long_edge: int) -> tuple[int, int, bool]:
    if width <= 0 or height <= 0:
        raise ValueError("Image dimensions must be positive.")
    if long_edge <= 0:
        raise ValueError("long_edge must be positive.")

    current_long = max(width, height)
    if current_long <= long_edge:
        return width, height, False

    scale = long_edge / current_long
    new_width = max(1, int(round(width * scale)))
    new_height = max(1, int(round(height * scale)))
    return new_width, new_height, True


def enforce_image_policy(
    image_path: str | Path,
    *,
    long_edge: int = 1920,
    image_format: str = "jpg",
    jpeg_quality: int = 92,
) -> ImagePolicyResult:
    """Resize/compress image to policy without upscaling."""
    target = Path(image_path)
    normalized_format = image_format.lower()
    if normalized_format in {"jpg", "jpeg"}:
        save_format = "JPEG"
    elif normalized_format == "png":
        save_format = "PNG"
    else:
        raise ValueError(f"Unsupported image format: {image_format}")

    with Image.open(target) as source:
        width, height = source.size
        new_width, new_height, resized = _target_size(width, height, long_edge)
        processed = source
        if resized:
            processed = source.resize((new_width, new_height), Image.Resampling.LANCZOS)

        if save_format == "JPEG":
            if processed.mode not in {"RGB", "L"}:
                processed = processed.convert("RGB")
            processed.save(target, format=save_format, quality=jpeg_quality, optimize=True)
        else:
            processed.save(target, format=save_format, optimize=True)

    with Image.open(target) as final_image:
        final_width, final_height = final_image.size

    return ImagePolicyResult(
        path=target.resolve(),
        width=final_width,
        height=final_height,
        resized=resized,
    )
