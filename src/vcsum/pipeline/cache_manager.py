"""Run directory manifests and SQLite cache management."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import sqlite3
from datetime import datetime, timezone

from ..models.cache import RunStatusSummary
from ..utils.json_io import write_json_atomic
from ..utils.paths import ensure_directory


@dataclass(frozen=True)
class RunLayout:
    """Deterministic run-directory layout."""

    run_dir: Path
    segment_root: Path
    video_manifest_path: Path
    segment_plan_path: Path
    run_manifest_path: Path
    frame_manifest_path: Path
    cache_db_path: Path


SCHEMA_SQL = [
    """
    CREATE TABLE IF NOT EXISTS videos (
      run_dir TEXT NOT NULL,
      video_path TEXT NOT NULL,
      duration_sec REAL,
      manifest_path TEXT NOT NULL,
      updated_at TEXT NOT NULL,
      PRIMARY KEY (run_dir, video_path)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS segments (
      run_dir TEXT NOT NULL,
      segment_id TEXT NOT NULL,
      start_sec REAL NOT NULL,
      end_sec REAL NOT NULL,
      duration_sec REAL NOT NULL,
      status TEXT NOT NULL,
      input_hash TEXT,
      frame_count INTEGER NOT NULL DEFAULT 0,
      error_message TEXT,
      updated_at TEXT NOT NULL,
      PRIMARY KEY (run_dir, segment_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS analysis_runs (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      run_dir TEXT NOT NULL,
      segment_id TEXT NOT NULL,
      status TEXT NOT NULL,
      attempts INTEGER NOT NULL DEFAULT 1,
      result_path TEXT,
      error_message TEXT,
      updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS results (
      run_dir TEXT NOT NULL,
      segment_id TEXT NOT NULL,
      is_valid INTEGER NOT NULL,
      confidence REAL,
      output_path TEXT NOT NULL,
      updated_at TEXT NOT NULL,
      PRIMARY KEY (run_dir, segment_id)
    )
    """,
]


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _connect(cache_db_path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(cache_db_path)
    connection.row_factory = sqlite3.Row
    return connection


def init_cache_db(cache_db_path: Path) -> Path:
    """Create SQLite cache schema when missing."""
    ensure_directory(cache_db_path.parent)
    with _connect(cache_db_path) as connection:
        for ddl in SCHEMA_SQL:
            connection.execute(ddl)
        segment_columns = {
            str(row["name"])
            for row in connection.execute("PRAGMA table_info(segments)").fetchall()
        }
        if "input_hash" not in segment_columns:
            connection.execute("ALTER TABLE segments ADD COLUMN input_hash TEXT")
        connection.commit()
    return cache_db_path


def prepare_run_layout(run_dir: str | Path) -> RunLayout:
    """Create deterministic run structure and return canonical paths."""
    root = ensure_directory(run_dir)
    segment_root = ensure_directory(root / "segments")
    cache_db_path = (root / "cache.db").resolve()
    init_cache_db(cache_db_path)
    return RunLayout(
        run_dir=root,
        segment_root=segment_root,
        video_manifest_path=root / "video_manifest.json",
        segment_plan_path=root / "segment_plan.json",
        run_manifest_path=root / "run_manifest.json",
        frame_manifest_path=root / "frame_manifest.json",
        cache_db_path=cache_db_path,
    )


def write_run_manifests(
    *,
    run_layout: RunLayout,
    video_manifest: dict,
    segment_plan: dict,
    ) -> None:
    """Write probe/plan manifests and a run manifest into run directory."""
    write_json_atomic(run_layout.video_manifest_path, video_manifest)
    write_json_atomic(run_layout.segment_plan_path, segment_plan)
    run_manifest = {
        "layout_version": 1,
        "run_dir": str(run_layout.run_dir),
        "segment_root": str(run_layout.segment_root),
        "video_manifest_path": str(run_layout.video_manifest_path),
        "segment_plan_path": str(run_layout.segment_plan_path),
        "frame_manifest_path": str(run_layout.frame_manifest_path),
        "cache_db_path": str(run_layout.cache_db_path),
        "segment_count": segment_plan.get("segment_count"),
        "video_path": video_manifest.get("video_path"),
        "strategy": segment_plan.get("strategy"),
    }
    write_json_atomic(run_layout.run_manifest_path, run_manifest)
    upsert_manifests_to_cache(run_layout=run_layout, video_manifest=video_manifest, segment_plan=segment_plan)


def upsert_manifests_to_cache(
    *,
    run_layout: RunLayout,
    video_manifest: dict,
    segment_plan: dict,
) -> None:
    """Upsert run-level and segment-level plan rows into cache database."""
    now = _utc_now()
    with _connect(run_layout.cache_db_path) as connection:
        connection.execute(
            """
            INSERT INTO videos (run_dir, video_path, duration_sec, manifest_path, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(run_dir, video_path)
            DO UPDATE SET
              duration_sec=excluded.duration_sec,
              manifest_path=excluded.manifest_path,
              updated_at=excluded.updated_at
            """,
            (
                str(run_layout.run_dir),
                str(video_manifest.get("video_path")),
                video_manifest.get("duration_sec"),
                str(run_layout.video_manifest_path),
                now,
            ),
        )

        for segment in segment_plan.get("segments", []):
            connection.execute(
                """
                INSERT INTO segments (
                  run_dir, segment_id, start_sec, end_sec, duration_sec, status, frame_count, error_message, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(run_dir, segment_id)
                DO UPDATE SET
                  start_sec=excluded.start_sec,
                  end_sec=excluded.end_sec,
                  duration_sec=excluded.duration_sec,
                  status=excluded.status,
                  updated_at=excluded.updated_at
                """,
                (
                    str(run_layout.run_dir),
                    str(segment.get("segment_id")),
                    float(segment.get("start_sec", 0)),
                    float(segment.get("end_sec", 0)),
                    float(segment.get("duration_sec", 0)),
                    "planned",
                    0,
                    None,
                    now,
                ),
            )
        connection.commit()


def update_segment_status(
    *,
    run_layout: RunLayout,
    segment_id: str,
    status: str,
    frame_count: int | None = None,
    error_message: str | None = None,
    input_hash: str | None = None,
) -> None:
    """Update one segment status in cache DB."""
    now = _utc_now()
    with _connect(run_layout.cache_db_path) as connection:
        if frame_count is None:
            connection.execute(
                """
                UPDATE segments
                SET status=?, error_message=?, input_hash=COALESCE(?, input_hash), updated_at=?
                WHERE run_dir=? AND segment_id=?
                """,
                (status, error_message, input_hash, now, str(run_layout.run_dir), segment_id),
            )
        else:
            connection.execute(
                """
                UPDATE segments
                SET status=?, frame_count=?, error_message=?, input_hash=COALESCE(?, input_hash), updated_at=?
                WHERE run_dir=? AND segment_id=?
                """,
                (
                    status,
                    frame_count,
                    error_message,
                    input_hash,
                    now,
                    str(run_layout.run_dir),
                    segment_id,
                ),
            )
        connection.commit()


def record_analysis_result(
    *,
    run_layout: RunLayout,
    segment_id: str,
    status: str,
    attempts: int,
    result_path: Path,
    is_valid: bool,
    confidence: float | None,
    error_message: str | None = None,
) -> None:
    """Record analysis execution and validated result status."""
    now = _utc_now()
    with _connect(run_layout.cache_db_path) as connection:
        connection.execute(
            """
            INSERT INTO analysis_runs (run_dir, segment_id, status, attempts, result_path, error_message, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(run_layout.run_dir),
                segment_id,
                status,
                attempts,
                str(result_path),
                error_message,
                now,
            ),
        )
        connection.execute(
            """
            INSERT INTO results (run_dir, segment_id, is_valid, confidence, output_path, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(run_dir, segment_id)
            DO UPDATE SET
              is_valid=excluded.is_valid,
              confidence=excluded.confidence,
              output_path=excluded.output_path,
              updated_at=excluded.updated_at
            """,
            (
                str(run_layout.run_dir),
                segment_id,
                1 if is_valid else 0,
                confidence,
                str(result_path),
                now,
            ),
        )
        connection.commit()


def query_run_status(run_layout: RunLayout) -> RunStatusSummary:
    """Return aggregated run status counts from cache DB."""
    with _connect(run_layout.cache_db_path) as connection:
        rows = connection.execute(
            """
            SELECT status, COUNT(*) AS count
            FROM segments
            WHERE run_dir=?
            GROUP BY status
            """,
            (str(run_layout.run_dir),),
        ).fetchall()
    status_counts = {str(row["status"]): int(row["count"]) for row in rows}
    return RunStatusSummary(
        run_dir=str(run_layout.run_dir),
        total_segments=sum(status_counts.values()),
        statuses=status_counts,
    )


def get_segment_state(run_layout: RunLayout, segment_id: str) -> dict | None:
    """Fetch segment status row from cache DB."""
    with _connect(run_layout.cache_db_path) as connection:
        row = connection.execute(
            """
            SELECT segment_id, status, input_hash, frame_count, error_message
            FROM segments
            WHERE run_dir=? AND segment_id=?
            """,
            (str(run_layout.run_dir), segment_id),
        ).fetchone()
    if row is None:
        return None
    return {
        "segment_id": row["segment_id"],
        "status": row["status"],
        "input_hash": row["input_hash"],
        "frame_count": row["frame_count"],
        "error_message": row["error_message"],
    }


def should_skip_segment(run_layout: RunLayout, segment_id: str, input_hash: str, result_path: Path) -> bool:
    """Decide whether segment can be skipped safely under resume mode."""
    state = get_segment_state(run_layout, segment_id)
    if state is None:
        return False
    return (
        state.get("status") == "analyzed"
        and state.get("input_hash") == input_hash
        and result_path.exists()
    )
