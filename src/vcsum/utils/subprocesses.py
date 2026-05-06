"""Safe subprocess helpers using argv lists only."""

from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter
import subprocess


@dataclass(frozen=True)
class CommandResult:
    """Result payload for subprocess execution."""

    argv: tuple[str, ...]
    returncode: int
    stdout: str
    stderr: str
    elapsed_ms: int
    error: str | None = None
    error_kind: str | None = None

    @property
    def ok(self) -> bool:
        return self.returncode == 0


def run_command(argv: list[str], timeout_sec: int = 30) -> CommandResult:
    """Run a subprocess command and capture stdout/stderr safely."""
    start = perf_counter()
    try:
        completed = subprocess.run(
            argv,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            timeout=timeout_sec,
        )
        elapsed_ms = int((perf_counter() - start) * 1000)
        return CommandResult(
            argv=tuple(argv),
            returncode=completed.returncode,
            stdout=completed.stdout,
            stderr=completed.stderr,
            elapsed_ms=elapsed_ms,
            error=None,
            error_kind=None if completed.returncode == 0 else "command_failed",
        )
    except FileNotFoundError as exc:
        elapsed_ms = int((perf_counter() - start) * 1000)
        return CommandResult(
            argv=tuple(argv),
            returncode=127,
            stdout="",
            stderr="",
            elapsed_ms=elapsed_ms,
            error=str(exc),
            error_kind="missing_executable",
        )
    except subprocess.TimeoutExpired as exc:
        elapsed_ms = int((perf_counter() - start) * 1000)
        stdout = exc.stdout if isinstance(exc.stdout, str) else ""
        stderr = exc.stderr if isinstance(exc.stderr, str) else ""
        return CommandResult(
            argv=tuple(argv),
            returncode=124,
            stdout=stdout,
            stderr=stderr,
            elapsed_ms=elapsed_ms,
            error=f"Command timed out after {timeout_sec}s",
            error_kind="timeout",
        )
