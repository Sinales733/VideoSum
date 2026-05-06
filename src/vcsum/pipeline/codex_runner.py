"""Codex CLI subprocess runner for segment analysis."""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path
import subprocess
import sys
from time import perf_counter

from .result_validator import validate_segment_result_text


@dataclass(frozen=True)
class CodexRunRequest:
    """Input contract for codex exec subprocess runs."""

    prompt: str
    segment_input_text: str
    image_paths: list[Path]
    output_schema_path: Path | None
    output_last_message_path: Path
    codex_bin: str = "codex"
    sandbox: str = "read-only"
    skip_git_repo_check: bool = True
    workdir: Path | None = None
    timeout_sec: int = 600


@dataclass(frozen=True)
class CodexRunResult:
    """Execution result for codex subprocess."""

    returncode: int
    elapsed_ms: int
    stdout: str
    stderr: str
    command: tuple[str, ...]
    command_shape: str
    output_path: Path

    @property
    def ok(self) -> bool:
        return self.returncode == 0


@dataclass(frozen=True)
class CodexValidationOutcome:
    """Outcome of codex execution with optional repair retries."""

    ok: bool
    stage: str
    attempts: int
    run_result: CodexRunResult
    validation_errors: list[str]


def build_codex_exec_command(request: CodexRunRequest) -> list[str]:
    """Build codex exec argv list based on verified local flags."""
    codex_prefix: list[str]
    codex_path = Path(request.codex_bin)
    if codex_path.suffix.lower() == ".py":
        codex_prefix = [sys.executable, str(codex_path)]
    else:
        codex_prefix = [request.codex_bin]

    command = [
        *codex_prefix,
        "exec",
        "--sandbox",
        request.sandbox,
    ]
    if request.skip_git_repo_check:
        command.append("--skip-git-repo-check")

    for image_path in request.image_paths:
        command.extend(["--image", str(image_path)])

    if request.output_schema_path is not None:
        command.extend(["--output-schema", str(request.output_schema_path)])
    command.extend(["--output-last-message", str(request.output_last_message_path)])
    command.append(request.prompt)
    return command


def _command_shape(command: list[str]) -> str:
    """Redact path-heavy command values while preserving argument structure."""
    redacted: list[str] = []
    mask_next_for = {"--image", "--output-schema", "--output-last-message"}
    prev: str | None = None
    for item in command:
        if prev in mask_next_for:
            redacted.append(f"<{prev[2:]}>")
        else:
            redacted.append(item)
        prev = item
    return " ".join(redacted)


def run_codex_exec(request: CodexRunRequest) -> CodexRunResult:
    """Execute codex exec with stdin segment input and capture outputs."""
    command = build_codex_exec_command(request)
    started = perf_counter()
    try:
        completed = subprocess.run(
            command,
            input=request.segment_input_text,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            cwd=str(request.workdir) if request.workdir else None,
            timeout=request.timeout_sec,
        )
        elapsed_ms = int((perf_counter() - started) * 1000)
        return CodexRunResult(
            returncode=completed.returncode,
            elapsed_ms=elapsed_ms,
            stdout=completed.stdout,
            stderr=completed.stderr,
            command=tuple(command),
            command_shape=_command_shape(command),
            output_path=request.output_last_message_path.resolve(),
        )
    except subprocess.TimeoutExpired:
        elapsed_ms = int((perf_counter() - started) * 1000)
        return CodexRunResult(
            returncode=124,
            elapsed_ms=elapsed_ms,
            stdout="",
            stderr=f"codex exec timed out after {request.timeout_sec}s",
            command=tuple(command),
            command_shape=_command_shape(command),
            output_path=request.output_last_message_path.resolve(),
        )


def _repair_prompt(
    *,
    base_repair_prompt: str,
    previous_output: str,
    validation_errors: list[str],
) -> str:
    errors_text = "\n".join(f"- {item}" for item in validation_errors)
    return (
        f"{base_repair_prompt}\n\n"
        "Validation errors:\n"
        f"{errors_text}\n\n"
        "Previous invalid output:\n"
        f"{previous_output}\n"
    )


def run_codex_with_repair(
    request: CodexRunRequest,
    *,
    schema_path: Path,
    repair_prompt_text: str,
    max_retries: int = 2,
) -> CodexValidationOutcome:
    """Run codex and retry with repair prompt when output fails validation."""
    if max_retries < 0:
        raise ValueError("max_retries must be >= 0")

    prior_output = ""
    prior_errors: list[str] = []
    run_result: CodexRunResult | None = None

    for attempt in range(1, max_retries + 2):
        current_request = request
        if attempt > 1:
            repair_prompt = _repair_prompt(
                base_repair_prompt=repair_prompt_text,
                previous_output=prior_output,
                validation_errors=prior_errors,
            )
            current_request = replace(request, prompt=repair_prompt)

        run_result = run_codex_exec(current_request)
        if not run_result.ok:
            return CodexValidationOutcome(
                ok=False,
                stage="codex_exec_failed",
                attempts=attempt,
                run_result=run_result,
                validation_errors=[],
            )
        if not run_result.output_path.exists():
            return CodexValidationOutcome(
                ok=False,
                stage="missing_output_file",
                attempts=attempt,
                run_result=run_result,
                validation_errors=["Codex execution completed without output file."],
            )

        raw_output = run_result.output_path.read_text(encoding="utf-8")
        validation = validate_segment_result_text(raw_output, schema_path=schema_path)
        if validation.ok:
            return CodexValidationOutcome(
                ok=True,
                stage="ok",
                attempts=attempt,
                run_result=run_result,
                validation_errors=[],
            )

        prior_output = raw_output
        prior_errors = validation.errors
        if attempt > max_retries:
            return CodexValidationOutcome(
                ok=False,
                stage="validation_failed",
                attempts=attempt,
                run_result=run_result,
                validation_errors=validation.errors,
            )

    assert run_result is not None
    return CodexValidationOutcome(
        ok=False,
        stage="unknown",
        attempts=max_retries + 1,
        run_result=run_result,
        validation_errors=["Unexpected retry loop termination."],
    )
