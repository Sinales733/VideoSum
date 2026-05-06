from __future__ import annotations

from pathlib import Path

from vcsum.config import initialize_workspace


def test_initialize_workspace_creates_default_files(tmp_path: Path) -> None:
    config_path = tmp_path / ".vcsum" / "config.toml"
    run_dir = tmp_path / "runs"

    created_config, created_run_dir, wrote = initialize_workspace(
        config_path=config_path,
        run_dir=run_dir,
    )

    assert wrote is True
    assert created_config.exists()
    assert created_run_dir.exists()
    assert "supported_extensions" in created_config.read_text(encoding="utf-8")


def test_initialize_workspace_handles_paths_with_spaces(tmp_path: Path) -> None:
    spaced_root = tmp_path / "folder with spaces"
    config_path = spaced_root / ".vcsum" / "config.toml"
    run_dir = spaced_root / "runs dir"

    created_config, created_run_dir, _ = initialize_workspace(
        config_path=config_path,
        run_dir=run_dir,
    )

    assert created_config.exists()
    assert created_run_dir.exists()
