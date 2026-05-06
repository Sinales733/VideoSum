from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from vcsum.pipeline import media_probe
from vcsum.pipeline.media_probe import MediaProbeError, probe_media
from vcsum.utils.subprocesses import CommandResult


def _make_short_video(path: Path) -> None:
    cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "lavfi",
        "-i",
        "testsrc=size=320x240:rate=25",
        "-t",
        "1",
        "-pix_fmt",
        "yuv420p",
        str(path),
    ]
    completed = subprocess.run(cmd, capture_output=True, text=True, check=False)
    assert completed.returncode == 0, completed.stderr


def test_probe_media_parses_core_fields(tmp_path: Path) -> None:
    video = tmp_path / "short.mp4"
    _make_short_video(video)

    manifest = probe_media(video)

    assert manifest.duration_sec > 0
    assert manifest.video_streams >= 1
    assert manifest.width == 320
    assert manifest.height == 240
    assert manifest.fps is None or manifest.fps > 0
    assert len(manifest.streams) >= 1


def test_probe_media_invalid_json_is_clear_error(tmp_path: Path, monkeypatch) -> None:
    video = tmp_path / "short.mp4"
    video.write_bytes(b"fake")

    def fake_run_command(argv: list[str], timeout_sec: int = 30) -> CommandResult:
        _ = (argv, timeout_sec)
        return CommandResult(
            argv=("ffprobe",),
            returncode=0,
            stdout="{bad json}",
            stderr="",
            elapsed_ms=1,
            error=None,
        )

    monkeypatch.setattr(media_probe, "run_command", fake_run_command)
    with pytest.raises(MediaProbeError, match="not valid JSON"):
        probe_media(video)


def test_probe_media_rejects_unsupported_extension(tmp_path: Path) -> None:
    file_path = tmp_path / "input.avi"
    file_path.write_bytes(b"fake")
    with pytest.raises(MediaProbeError, match="Unsupported extension"):
        probe_media(file_path)
