from __future__ import annotations

import json
from pathlib import Path

from vcsum.pipeline.codex_runner import (
    CodexRunRequest,
    build_codex_exec_command,
    run_codex_exec,
)


def _request(tmp_path: Path) -> CodexRunRequest:
    image = tmp_path / "frame_001.jpg"
    image.write_bytes(b"fake-image")
    schema = tmp_path / "schema.json"
    schema.write_text('{"type":"object"}', encoding="utf-8")
    output = tmp_path / "segment_result.json"
    return CodexRunRequest(
        codex_bin=str(Path("tests/fixtures/fake_codex.py").resolve()),
        prompt="analyze this segment",
        segment_input_text="segment input body",
        image_paths=[image],
        output_schema_path=schema,
        output_last_message_path=output,
        sandbox="read-only",
        skip_git_repo_check=True,
        timeout_sec=30,
    )


def test_build_codex_exec_command_uses_verified_flags(tmp_path: Path) -> None:
    request = _request(tmp_path)
    command = build_codex_exec_command(request)
    joined = " ".join(command)
    assert "--sandbox" in command
    assert "--skip-git-repo-check" in command
    assert "--output-schema" in command
    assert "--output-last-message" in command
    assert "--ask-for-approval" not in joined


def test_run_codex_exec_with_fake_binary(tmp_path: Path, monkeypatch) -> None:
    request = _request(tmp_path)
    monkeypatch.setenv("FAKE_CODEX_MODE", "valid")
    result = run_codex_exec(request)
    assert result.ok is True
    assert result.output_path.exists()
    payload = json.loads(result.output_path.read_text(encoding="utf-8"))
    assert payload["image_count"] == 1
    assert payload["stdin_len"] == len(request.segment_input_text)
    assert "--image <image>" in result.command_shape


def test_run_codex_exec_nonzero(tmp_path: Path, monkeypatch) -> None:
    request = _request(tmp_path)
    monkeypatch.setenv("FAKE_CODEX_MODE", "nonzero")
    result = run_codex_exec(request)
    assert result.ok is False
    assert result.returncode == 3
