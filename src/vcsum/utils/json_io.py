"""JSON read/write helpers."""

from __future__ import annotations

import json
from pathlib import Path
from uuid import uuid4

from .paths import ensure_directory, resolve_path


def read_json(path: str | Path) -> dict:
    """Read JSON object from disk."""
    target = resolve_path(path)
    return json.loads(target.read_text(encoding="utf-8"))


def write_json_atomic(path: str | Path, payload: dict) -> Path:
    """Atomically write JSON to disk."""
    target = resolve_path(path)
    ensure_directory(target.parent)
    temp_name = f".{target.name}.{uuid4().hex}.tmp"
    temp_path = target.parent / temp_name
    temp_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    temp_path.replace(target)
    return target
