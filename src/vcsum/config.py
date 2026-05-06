"""Configuration defaults and workspace initialization."""

from __future__ import annotations

from pathlib import Path

from .utils.paths import ensure_directory, resolve_path

DEFAULT_CONFIG_TOML = """[video]
supported_extensions = ["mp4", "mkv", "webm", "mov"]

[segment]
strategy = "fixed"
segment_minutes = 3
min_segment_sec = 60
max_segment_sec = 300

[frames]
frame_interval_sec = 15
max_frames_per_segment = 6
long_edge = 1920
image_format = "jpg"
jpeg_quality = 92
dedupe = true

[codex]
enabled = false
sandbox = "read-only"
timeout_sec = 600
retries = 2
concurrency = 1
skip_git_repo_check = true

[optional]
ocr = "none"
asr = "none"

[privacy]
dry_run_default = false
local_only = false
redact_user_paths = true
save_codex_jsonl = true
save_raw_codex_stderr = true
"""


def write_default_config(config_path: Path, overwrite: bool = False) -> tuple[Path, bool]:
    """Write default config TOML file when missing or overwrite is requested."""
    target = resolve_path(config_path)
    ensure_directory(target.parent)

    should_write = overwrite or (not target.exists())
    if should_write:
        target.write_text(DEFAULT_CONFIG_TOML, encoding="utf-8", newline="\n")

    return target, should_write


def initialize_workspace(
    config_path: Path = Path(".vcsum/config.toml"),
    run_dir: Path = Path("runs"),
    overwrite: bool = False,
) -> tuple[Path, Path, bool]:
    """Initialize config and run directory for local CLI operations."""
    config_target, wrote_config = write_default_config(config_path=config_path, overwrite=overwrite)
    run_target = ensure_directory(run_dir)
    return config_target, run_target, wrote_config
