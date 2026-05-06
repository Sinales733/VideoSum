"""Cache-related models."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RunStatusSummary:
    """Aggregated status counts for one run."""

    run_dir: str
    total_segments: int
    statuses: dict[str, int]
