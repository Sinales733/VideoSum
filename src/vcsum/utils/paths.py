"""Path utilities with explicit Windows-safe behavior."""

from __future__ import annotations

from pathlib import Path


def resolve_path(path_like: str | Path, base: Path | None = None) -> Path:
    """Resolve a path against a base directory and expand user home markers."""
    candidate = Path(path_like).expanduser()
    if not candidate.is_absolute():
        root = Path.cwd() if base is None else Path(base).expanduser()
        candidate = root / candidate
    return candidate.resolve()


def ensure_directory(path_like: str | Path, base: Path | None = None) -> Path:
    """Create a directory if needed and return the resolved path."""
    resolved = resolve_path(path_like, base=base)
    resolved.mkdir(parents=True, exist_ok=True)
    return resolved
