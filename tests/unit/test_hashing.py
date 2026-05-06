from __future__ import annotations

from pathlib import Path

from PIL import Image

from vcsum.utils.hashing import is_low_information_image, sha256_file


def test_sha256_file_stable_for_same_content(tmp_path: Path) -> None:
    first = tmp_path / "a.bin"
    second = tmp_path / "b.bin"
    first.write_bytes(b"same-content")
    second.write_bytes(b"same-content")
    assert sha256_file(first) == sha256_file(second)


def test_is_low_information_image(tmp_path: Path) -> None:
    flat = tmp_path / "flat.jpg"
    noisy = tmp_path / "noisy.jpg"

    Image.new("RGB", (200, 200), color=(120, 120, 120)).save(flat, format="JPEG", quality=95)

    noise = Image.effect_noise((200, 200), 100.0).convert("L")
    noise.convert("RGB").save(noisy, format="JPEG", quality=95)

    assert is_low_information_image(flat) is True
    assert is_low_information_image(noisy) is False
