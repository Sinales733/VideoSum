from __future__ import annotations

from pathlib import Path

from vcsum.pipeline.codex_runner import CodexRunRequest, run_codex_with_repair


def _request(tmp_path: Path) -> CodexRunRequest:
    image = tmp_path / "frame_001.jpg"
    image.write_bytes(b"fake")
    schema_path = Path("schemas/segment_result.schema.json").resolve()
    output_path = tmp_path / "segment_result.json"
    return CodexRunRequest(
        codex_bin=str(Path("tests/fixtures/fake_codex.py").resolve()),
        prompt="base prompt",
        segment_input_text="segment input",
        image_paths=[image],
        output_schema_path=schema_path,
        output_last_message_path=output_path,
        sandbox="read-only",
        skip_git_repo_check=True,
        timeout_sec=30,
    )


def test_invalid_json_enters_repair_retry(tmp_path: Path, monkeypatch) -> None:
    request = _request(tmp_path)
    state_file = tmp_path / "retry_state.txt"
    monkeypatch.setenv("FAKE_CODEX_MODE", "retry_once")
    monkeypatch.setenv("FAKE_CODEX_STATE_FILE", str(state_file))

    outcome = run_codex_with_repair(
        request,
        schema_path=request.output_schema_path,
        repair_prompt_text="repair prompt",
        max_retries=2,
    )
    assert outcome.ok is True
    assert outcome.attempts == 2


def test_retry_count_is_bounded(tmp_path: Path, monkeypatch) -> None:
    request = _request(tmp_path)
    monkeypatch.setenv("FAKE_CODEX_MODE", "invalid_json")

    outcome = run_codex_with_repair(
        request,
        schema_path=request.output_schema_path,
        repair_prompt_text="repair prompt",
        max_retries=1,
    )
    assert outcome.ok is False
    assert outcome.stage == "validation_failed"
    assert outcome.attempts == 2
