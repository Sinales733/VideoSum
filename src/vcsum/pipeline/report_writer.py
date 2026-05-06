"""Write merge output artifacts."""

from __future__ import annotations

import json
from pathlib import Path

from ..utils.paths import ensure_directory


def write_markdown(path: str | Path, content: str) -> Path:
    """Write markdown text with UTF-8 and trailing newline."""
    target = Path(path).resolve()
    ensure_directory(target.parent)
    target.write_text(content.rstrip() + "\n", encoding="utf-8", newline="\n")
    return target


def write_json(path: str | Path, payload: dict) -> Path:
    """Write pretty JSON output."""
    target = Path(path).resolve()
    ensure_directory(target.parent)
    target.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return target


def write_jsonl(path: str | Path, rows: list[dict]) -> Path:
    """Write JSONL rows deterministically."""
    target = Path(path).resolve()
    ensure_directory(target.parent)
    lines = [json.dumps(row, ensure_ascii=False, separators=(",", ":")) for row in rows]
    target.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8", newline="\n")
    return target
