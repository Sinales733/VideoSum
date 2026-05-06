from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from vcsum.utils.prompt_loader import load_prompt_text


def test_load_prompt_text_from_override_file(tmp_path: Path) -> None:
    prompt_file = tmp_path / "custom_prompt.md"
    prompt_file.write_text("custom prompt body", encoding="utf-8")
    assert load_prompt_text(prompt_file) == "custom prompt body"


def test_analyze_help_exposes_prompt_override() -> None:
    completed = subprocess.run(
        [sys.executable, "-m", "vcsum", "analyze", "--help"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0
    assert "--prompt" in completed.stdout
