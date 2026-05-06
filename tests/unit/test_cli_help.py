from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def test_python_module_help() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    env = os.environ.copy()
    src_path = str(repo_root / "src")
    existing = env.get("PYTHONPATH")
    env["PYTHONPATH"] = src_path if not existing else f"{src_path}{os.pathsep}{existing}"

    completed = subprocess.run(
        [sys.executable, "-m", "vcsum", "--help"],
        cwd=repo_root,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr
    assert "VideoSum" in completed.stdout or "Usage" in completed.stdout
