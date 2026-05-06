from __future__ import annotations

from pathlib import Path

from PIL import Image

from vcsum.utils.images import enforce_image_policy


def _create_image(path: Path, size: tuple[int, int]) -> None:
    image = Image.new("RGB", size=size, color=(20, 80, 160))
    image.save(path, format="JPEG", quality=95)


def test_enforce_image_policy_downscales_to_long_edge(tmp_path: Path) -> None:
    image_path = tmp_path / "large.jpg"
    _create_image(image_path, (4000, 1000))

    result = enforce_image_policy(image_path, long_edge=1920, image_format="jpg", jpeg_quality=85)
    assert result.resized is True
    assert max(result.width, result.height) == 1920
    assert (result.width, result.height) == (1920, 480)


def test_enforce_image_policy_does_not_upscale_small_images(tmp_path: Path) -> None:
    image_path = tmp_path / "small.jpg"
    _create_image(image_path, (400, 200))

    result = enforce_image_policy(image_path, long_edge=1920, image_format="jpg", jpeg_quality=85)
    assert result.resized is False
    assert (result.width, result.height) == (400, 200)
