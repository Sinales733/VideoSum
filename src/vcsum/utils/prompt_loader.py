"""Prompt template loading utilities."""

from __future__ import annotations

from pathlib import Path

from .paths import resolve_path


def load_prompt_text(prompt_path: str | Path) -> str:
    """Load prompt text from file with conservative encoding fallback."""
    target = resolve_path(prompt_path)
    if not target.exists():
        raise FileNotFoundError(f"Prompt file not found: {target}")

    last_error: Exception | None = None
    for encoding in ("utf-8", "utf-8-sig", "gb18030"):
        try:
            text = target.read_text(encoding=encoding)
            if text.strip():
                return text
            raise ValueError(f"Prompt file is empty: {target}")
        except Exception as exc:  # noqa: PERF203
            last_error = exc
    assert last_error is not None
    raise last_error
