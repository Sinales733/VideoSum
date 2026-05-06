from __future__ import annotations

import json
from pathlib import Path

from vcsum.pipeline.result_validator import (
    validate_segment_result_dict,
    validate_segment_result_text,
)


def _load_fixture(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_valid_fixture_passes() -> None:
    fixture = _load_fixture(Path("tests/fixtures/sample_segment_result_valid.json"))
    result = validate_segment_result_dict(fixture)
    assert result.ok is True
    assert result.errors == []


def test_invalid_json_fails() -> None:
    result = validate_segment_result_text("{invalid")
    assert result.ok is False
    assert any("Invalid JSON" in item for item in result.errors)


def test_schema_invalid_json_fails() -> None:
    fixture = _load_fixture(Path("tests/fixtures/sample_segment_result_valid.json"))
    fixture.pop("summary")
    result = validate_segment_result_dict(fixture)
    assert result.ok is False
    assert any("Schema error" in item for item in result.errors)


def test_extra_fields_fail() -> None:
    fixture = _load_fixture(Path("tests/fixtures/sample_segment_result_invalid.json"))
    result = validate_segment_result_dict(fixture)
    assert result.ok is False
    assert any("additional properties" in item.lower() for item in result.errors)
