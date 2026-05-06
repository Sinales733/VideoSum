from __future__ import annotations

from pathlib import Path

from vcsum.utils.json_io import read_json, write_json_atomic


def test_write_json_atomic_and_read_json(tmp_path: Path) -> None:
    target = tmp_path / "sample.json"
    first = {"value": 1}
    second = {"value": 2, "label": "updated"}

    written = write_json_atomic(target, first)
    assert written == target.resolve()
    assert read_json(target) == first

    write_json_atomic(target, second)
    assert read_json(target) == second


def test_write_json_atomic_no_tmp_artifacts(tmp_path: Path) -> None:
    target = tmp_path / "nested" / "manifest.json"
    write_json_atomic(target, {"ok": True})
    assert target.exists()
    temp_candidates = list(target.parent.glob("*.tmp"))
    assert temp_candidates == []
