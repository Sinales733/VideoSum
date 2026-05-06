"""Runtime dependency checks for VideoSum."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from ..utils.subprocesses import CommandResult, run_command


@dataclass(frozen=True)
class DoctorCheck:
    """Single dependency check result."""

    name: str
    command: tuple[str, ...]
    ok: bool
    summary: str
    detail: str
    elapsed_ms: int


def _first_nonempty_line(*chunks: str) -> str:
    for chunk in chunks:
        for line in chunk.splitlines():
            stripped = line.strip()
            if stripped:
                return stripped
    return ""


def _to_check(name: str, result: CommandResult) -> DoctorCheck:
    headline = _first_nonempty_line(result.stdout, result.stderr)
    if result.ok:
        summary = headline or "ok"
        detail = ""
    elif result.error:
        summary = "missing or not executable"
        detail = result.error
    else:
        summary = f"command failed (exit={result.returncode})"
        detail = headline or "No output captured."

    return DoctorCheck(
        name=name,
        command=result.argv,
        ok=result.ok,
        summary=summary,
        detail=detail,
        elapsed_ms=result.elapsed_ms,
    )


def run_doctor(
    *,
    check_codex: bool = False,
    check_ocr: bool = False,
    check_asr: bool = False,
) -> list[DoctorCheck]:
    """Execute doctor checks and return all results."""
    checks: list[DoctorCheck] = []

    required_commands: list[tuple[str, list[str]]] = [
        ("python", ["python", "--version"]),
        ("ffmpeg", ["ffmpeg", "-version"]),
        ("ffprobe", ["ffprobe", "-version"]),
    ]

    optional_commands: list[tuple[str, list[str]]] = []
    if check_codex:
        optional_commands.extend(
            [
                ("codex", ["codex", "--version"]),
                ("codex_exec_help", ["codex", "exec", "--help"]),
            ]
        )
    if check_ocr:
        optional_commands.append(("tesseract", ["tesseract", "--version"]))
    if check_asr:
        optional_commands.append(("ffmpeg_asr_dependency", ["ffmpeg", "-version"]))

    for name, argv in required_commands + optional_commands:
        checks.append(_to_check(name=name, result=run_command(argv)))

    return checks


def doctor_has_failures(checks: Iterable[DoctorCheck]) -> bool:
    """Return whether any check failed."""
    return any(not check.ok for check in checks)


def format_doctor_report(checks: Iterable[DoctorCheck]) -> str:
    """Render a human-readable doctor report."""
    lines = ["VideoSum doctor report:"]
    for check in checks:
        status = "OK" if check.ok else "FAIL"
        command_text = " ".join(check.command)
        lines.append(f"- [{status}] {check.name}: {check.summary}")
        lines.append(f"  command: {command_text}")
        lines.append(f"  elapsed_ms: {check.elapsed_ms}")
        if check.detail:
            lines.append(f"  detail: {check.detail}")
    return "\n".join(lines)
