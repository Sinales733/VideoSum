from __future__ import annotations

from vcsum.errors import classify_error


def test_classify_ffmpeg_missing() -> None:
    err = classify_error("ffmpeg executable not found")
    assert err.code == "ffmpeg_missing"


def test_classify_ffprobe_failure() -> None:
    err = classify_error("ffprobe output was not valid JSON")
    assert err.code == "ffprobe_failure"


def test_classify_no_frames() -> None:
    err = classify_error("No frame images found under path")
    assert err.code == "no_frames"


def test_classify_codex_timeout() -> None:
    err = classify_error("codex exec timed out after 600s")
    assert err.code == "codex_timeout"


def test_classify_validation_failure() -> None:
    err = classify_error("status=validation_failed")
    assert err.code == "validation_failure"


def test_classify_optional_dependency_missing() -> None:
    err = classify_error("ModuleNotFoundError: No module named 'pillow'")
    assert err.code == "optional_dependency_missing"


def test_classify_windows_path_issue() -> None:
    err = classify_error("python.exe: can't open file 'C:\\bad path\\tool.py'")
    assert err.code == "windows_path_quoting"
