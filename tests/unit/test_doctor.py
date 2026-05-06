from __future__ import annotations

from vcsum.pipeline import doctor as doctor_module
from vcsum.utils.subprocesses import CommandResult


def _ok_result(argv: list[str]) -> CommandResult:
    return CommandResult(
        argv=tuple(argv),
        returncode=0,
        stdout="ok",
        stderr="",
        elapsed_ms=1,
        error=None,
    )


def test_run_doctor_required_checks(monkeypatch) -> None:
    monkeypatch.setattr(doctor_module, "run_command", _ok_result)
    checks = doctor_module.run_doctor()
    names = [check.name for check in checks]
    assert names == ["python", "ffmpeg", "ffprobe"]
    assert doctor_module.doctor_has_failures(checks) is False


def test_run_doctor_with_codex_checks(monkeypatch) -> None:
    monkeypatch.setattr(doctor_module, "run_command", _ok_result)
    checks = doctor_module.run_doctor(check_codex=True)
    names = [check.name for check in checks]
    assert "codex" in names
    assert "codex_exec_help" in names


def test_format_doctor_report_with_failure() -> None:
    checks = [
        doctor_module.DoctorCheck(
            name="ffmpeg",
            command=("ffmpeg", "-version"),
            ok=False,
            summary="missing or not executable",
            detail="not found",
            elapsed_ms=3,
        )
    ]
    report = doctor_module.format_doctor_report(checks)
    assert "[FAIL] ffmpeg" in report
    assert "detail: not found" in report
    assert doctor_module.doctor_has_failures(checks) is True
