from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys


def test_analyze_batch_and_resume_skip(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[2]
    video = repo_root / "tests" / "fixtures" / "videos" / "short.mp4"
    run_dir = tmp_path / "run demo"
    fake_codex = repo_root / "tests" / "fixtures" / "fake_codex.py"

    extract = subprocess.run(
        [sys.executable, "-m", "vcsum", "extract", str(video), "--run", str(run_dir)],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    assert extract.returncode == 0, extract.stderr

    env = os.environ.copy()
    env["VCSUM_CODEX_BIN"] = str(fake_codex)
    env["FAKE_CODEX_MODE"] = "schema_valid"

    first = subprocess.run(
        [sys.executable, "-m", "vcsum", "analyze", "--run", str(run_dir), "--codex"],
        cwd=repo_root,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert first.returncode == 0, first.stderr
    assert "success=1" in first.stdout

    second = subprocess.run(
        [sys.executable, "-m", "vcsum", "analyze", "--run", str(run_dir), "--codex", "--resume"],
        cwd=repo_root,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert second.returncode == 0, second.stderr
    assert "skipped=1" in second.stdout
