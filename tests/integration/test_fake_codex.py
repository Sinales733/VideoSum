from __future__ import annotations

from pathlib import Path

from vcsum.pipeline.codex_runner import CodexRunRequest, run_codex_exec
from vcsum.pipeline.result_validator import validate_segment_result_text


def _request(tmp_path: Path, *, timeout_sec: int = 30) -> CodexRunRequest:
    image = tmp_path / "frame_001.jpg"
    image.write_bytes(b"fake")
    schema = Path("schemas/segment_result.schema.json").resolve()
    output = tmp_path / "segment_result.json"
    return CodexRunRequest(
        codex_bin=str(Path("tests/fixtures/fake_codex.py").resolve()),
        prompt="prompt",
        segment_input_text="segment input",
        image_paths=[image],
        output_schema_path=schema,
        output_last_message_path=output,
        sandbox="read-only",
        skip_git_repo_check=True,
        timeout_sec=timeout_sec,
    )


def test_fake_codex_schema_valid_mode(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("FAKE_CODEX_MODE", "schema_valid")
    result = run_codex_exec(_request(tmp_path))
    assert result.ok is True
    validation = validate_segment_result_text(result.output_path.read_text(encoding="utf-8"))
    assert validation.ok is True


def test_fake_codex_invalid_json_mode(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("FAKE_CODEX_MODE", "invalid_json")
    result = run_codex_exec(_request(tmp_path))
    assert result.ok is True
    validation = validate_segment_result_text(result.output_path.read_text(encoding="utf-8"))
    assert validation.ok is False
    assert any("Invalid JSON" in item for item in validation.errors)


def test_fake_codex_schema_invalid_mode(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("FAKE_CODEX_MODE", "schema_invalid")
    result = run_codex_exec(_request(tmp_path))
    assert result.ok is True
    validation = validate_segment_result_text(result.output_path.read_text(encoding="utf-8"))
    assert validation.ok is False
    assert any("Schema error" in item for item in validation.errors)


def test_fake_codex_nonzero_mode(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("FAKE_CODEX_MODE", "nonzero")
    result = run_codex_exec(_request(tmp_path))
    assert result.ok is False
    assert result.returncode == 3


def test_fake_codex_timeout_mode(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("FAKE_CODEX_MODE", "timeout")
    result = run_codex_exec(_request(tmp_path, timeout_sec=1))
    assert result.ok is False
    assert result.returncode == 124
