"""Validation for segment_result JSON payloads."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from ..utils.json_io import read_json
from ..utils.paths import resolve_path

EVIDENCE_REF_KEYS = {"evidence_refs", "related_evidence_refs"}


@dataclass(frozen=True)
class ValidationResult:
    """Validation result payload."""

    ok: bool
    errors: list[str]
    data: dict[str, Any] | None


def load_segment_schema(schema_path: str | Path = Path("schemas/segment_result.schema.json")) -> dict[str, Any]:
    """Load segment-result schema from disk."""
    return read_json(resolve_path(schema_path))


def validate_segment_result_text(
    raw_text: str,
    *,
    schema_path: str | Path = Path("schemas/segment_result.schema.json"),
) -> ValidationResult:
    """Parse and validate raw result text."""
    try:
        data = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        return ValidationResult(
            ok=False,
            errors=[f"Invalid JSON: {exc.msg} (line {exc.lineno}, col {exc.colno})"],
            data=None,
        )

    if not isinstance(data, dict):
        return ValidationResult(ok=False, errors=["Top-level JSON must be an object."], data=None)
    return validate_segment_result_dict(data, schema_path=schema_path)


def _schema_errors(payload: dict[str, Any], schema: dict[str, Any]) -> list[str]:
    validator = Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(payload), key=lambda item: list(item.path))
    messages: list[str] = []
    for err in errors:
        path = ".".join(str(p) for p in err.path) or "$"
        messages.append(f"Schema error at {path}: {err.message}")
    return messages


def _collect_dangling_evidence_refs(payload: Any) -> list[str]:
    evidence_list = payload.get("evidence", []) if isinstance(payload, dict) else []
    evidence_ids = {
        item.get("id")
        for item in evidence_list
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    }

    dangling: list[str] = []

    def walk(value: Any, path: str) -> None:
        if isinstance(value, dict):
            for key, child in value.items():
                next_path = f"{path}.{key}" if path else key
                if key in EVIDENCE_REF_KEYS and isinstance(child, list):
                    for idx, ref in enumerate(child):
                        if isinstance(ref, str) and ref not in evidence_ids:
                            dangling.append(f"Dangling evidence ref `{ref}` at {next_path}[{idx}]")
                walk(child, next_path)
        elif isinstance(value, list):
            for idx, child in enumerate(value):
                next_path = f"{path}[{idx}]"
                walk(child, next_path)

    walk(payload, "")
    return sorted(set(dangling))


def validate_segment_result_dict(
    payload: dict[str, Any],
    *,
    schema_path: str | Path = Path("schemas/segment_result.schema.json"),
) -> ValidationResult:
    """Validate parsed segment-result dictionary against schema and refs."""
    schema = load_segment_schema(schema_path)
    errors = _schema_errors(payload, schema)
    if not errors:
        errors.extend(_collect_dangling_evidence_refs(payload))
    return ValidationResult(ok=not errors, errors=errors, data=payload)
