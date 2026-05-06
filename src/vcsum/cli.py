"""CLI entrypoint for VideoSum."""

from __future__ import annotations

import json
import os
import hashlib
from pathlib import Path

import typer

from .errors import classify_error
from .pipeline.doctor import doctor_has_failures, format_doctor_report, run_doctor
from .pipeline.media_probe import MediaProbeError, manifest_to_dict, probe_media
from .pipeline.segmenter import (
    SegmenterError,
    build_fixed_segment_plan,
    build_scene_segment_plan,
    segment_plan_to_dict,
)
from .pipeline.frame_sampler import frame_batch_to_dict, sample_segment_frames
from .pipeline.segment_pack_builder import build_segment_pack
from .pipeline.merger import MergeError, run_local_merge, run_optional_codex_merge
from .pipeline.cache_manager import (
    prepare_run_layout,
    query_run_status,
    record_analysis_result,
    should_skip_segment,
    update_segment_status,
    write_run_manifests,
)
from .pipeline.codex_runner import CodexRunRequest, run_codex_with_repair
from .config import initialize_workspace
from .utils.json_io import write_json_atomic
from .utils.paths import ensure_directory
from .utils.prompt_loader import load_prompt_text
from .providers.scene import get_scene_provider

app = typer.Typer(
    help="VideoSum local CLI for Codex-compatible segment workflows.",
    add_completion=False,
    no_args_is_help=True,
)


@app.callback()
def callback() -> None:
    """VideoSum command line interface."""


def _not_implemented(command: str) -> None:
    typer.echo(f"`{command}` is not implemented yet.")
    raise typer.Exit(code=0)


def _raise_classified(detail: str, exit_code: int = 1) -> None:
    classified = classify_error(detail)
    typer.echo(classified.render(), err=True)
    raise typer.Exit(code=exit_code)


def _compute_segment_input_hash(segment_dir: Path) -> str:
    hasher = hashlib.sha256()
    candidate_files = [segment_dir / "metadata.json", segment_dir / "segment_input.md"]
    frame_files = sorted(list((segment_dir / "frames").glob("*.jpg")) + list((segment_dir / "frames").glob("*.png")))
    candidate_files.extend(frame_files)

    for file_path in candidate_files:
        if not file_path.exists():
            continue
        rel_name = str(file_path.relative_to(segment_dir)).replace("\\", "/")
        hasher.update(rel_name.encode("utf-8"))
        hasher.update(file_path.read_bytes())
    return hasher.hexdigest()


def _analyze_single_segment(
    *,
    run_layout,
    run_dir: Path,
    segment_id: str,
    prompt_text: str,
    repair_prompt_text: str,
    schema_path: Path,
    selected_codex_bin: str,
    resume: bool,
) -> tuple[bool, bool, str]:
    segment_dir = run_layout.segment_root / segment_id
    segment_input_path = segment_dir / "segment_input.md"
    frames_dir = segment_dir / "frames"
    output_path = segment_dir / "segment_result.json"

    if not segment_input_path.exists():
        return False, False, f"Missing segment input: {segment_input_path}"
    image_paths = sorted(list(frames_dir.glob("*.jpg")) + list(frames_dir.glob("*.png")))
    if not image_paths:
        return False, False, f"No frame images found under: {frames_dir}"

    input_hash = _compute_segment_input_hash(segment_dir)
    if resume and should_skip_segment(run_layout, segment_id, input_hash, output_path):
        return True, True, f"Resume skip: {segment_id} already analyzed with matching input hash."

    segment_input = segment_input_path.read_text(encoding="utf-8")
    request = CodexRunRequest(
        codex_bin=selected_codex_bin,
        prompt=prompt_text,
        segment_input_text=segment_input,
        image_paths=image_paths,
        output_schema_path=schema_path,
        output_last_message_path=output_path,
        sandbox="read-only",
        skip_git_repo_check=True,
        workdir=run_dir,
        timeout_sec=600,
    )
    outcome = run_codex_with_repair(
        request,
        schema_path=schema_path,
        repair_prompt_text=repair_prompt_text,
        max_retries=2,
    )
    if not outcome.ok:
        report_path = segment_dir / "validation_report.json"
        report = {
            "status": outcome.stage,
            "attempts": outcome.attempts,
            "returncode": outcome.run_result.returncode,
            "command_shape": outcome.run_result.command_shape,
            "stderr": outcome.run_result.stderr,
            "errors": outcome.validation_errors,
        }
        write_json_atomic(report_path, report)
        update_segment_status(
            run_layout=run_layout,
            segment_id=segment_id,
            status=outcome.stage,
            error_message=outcome.run_result.stderr or "; ".join(outcome.validation_errors),
            input_hash=input_hash,
        )
        record_analysis_result(
            run_layout=run_layout,
            segment_id=segment_id,
            status=outcome.stage,
            attempts=outcome.attempts,
            result_path=output_path,
            is_valid=False,
            confidence=None,
            error_message=outcome.run_result.stderr or "; ".join(outcome.validation_errors),
        )
        return False, False, f"Codex execution failed for {segment_id}. Validation report: {report_path}"

    if not output_path.exists():
        return False, False, f"Codex did not create output file: {output_path}"

    result_payload = json.loads(output_path.read_text(encoding="utf-8"))
    confidence_value = result_payload.get("confidence") if isinstance(result_payload, dict) else None
    update_segment_status(
        run_layout=run_layout,
        segment_id=segment_id,
        status="analyzed",
        error_message=None,
        input_hash=input_hash,
    )
    record_analysis_result(
        run_layout=run_layout,
        segment_id=segment_id,
        status="analyzed",
        attempts=outcome.attempts,
        result_path=output_path,
        is_valid=True,
        confidence=confidence_value if isinstance(confidence_value, (int, float)) else None,
    )
    return True, False, f"Segment analysis valid: {output_path} (attempts={outcome.attempts})"


@app.command()
def init(
    config: Path = typer.Option(
        Path(".vcsum/config.toml"),
        "--config",
        help="Target config file path.",
    ),
    run_dir: Path = typer.Option(Path("runs"), "--run-dir", help="Run directory."),
    overwrite: bool = typer.Option(
        False,
        "--overwrite",
        help="Overwrite existing config file if present.",
    ),
) -> None:
    """Initialize local config and run directory structure."""
    config_target, run_target, wrote = initialize_workspace(
        config_path=config,
        run_dir=run_dir,
        overwrite=overwrite,
    )
    if wrote:
        typer.echo(f"Created config: {config_target}")
    else:
        typer.echo(f"Config exists (unchanged): {config_target}")
    typer.echo(f"Ensured run directory: {run_target}")


@app.command()
def doctor(
    check_codex: bool = typer.Option(False, "--check-codex", help="Check Codex CLI."),
    check_ocr: bool = typer.Option(False, "--check-ocr", help="Check optional OCR stack."),
    check_asr: bool = typer.Option(False, "--check-asr", help="Check optional ASR stack."),
) -> None:
    """Check local runtime dependencies."""
    checks = run_doctor(
        check_codex=check_codex,
        check_ocr=check_ocr,
        check_asr=check_asr,
    )
    typer.echo(format_doctor_report(checks))
    if doctor_has_failures(checks):
        raise typer.Exit(code=1)


@app.command()
def probe(
    video: Path = typer.Argument(..., help="Local video path."),
    output: Path = typer.Option(
        Path("video_manifest.json"),
        "--output",
        help="Output manifest path.",
    ),
    json_output: bool = typer.Option(False, "--json", help="Print JSON to stdout."),
) -> None:
    """Probe media metadata with ffprobe."""
    try:
        manifest = probe_media(video)
    except MediaProbeError as exc:
        _raise_classified(f"probe failed: {exc}")

    payload = manifest_to_dict(manifest)
    written_path = write_json_atomic(output, payload)
    typer.echo(f"Wrote video manifest: {written_path}")
    if json_output:
        typer.echo(json.dumps(payload, ensure_ascii=False, indent=2))


@app.command()
def plan(
    video: Path = typer.Argument(..., help="Local video path."),
    segment_minutes: int = typer.Option(
        3,
        "--segment-minutes",
        min=1,
        help="Fixed segment size in minutes.",
    ),
    strategy: str = typer.Option("fixed", "--strategy", help="Segmentation strategy."),
    run: Path | None = typer.Option(None, "--run", help="Optional run directory."),
) -> None:
    """Generate a segment plan from media metadata."""
    normalized_strategy = strategy.strip().lower()
    if normalized_strategy not in {"fixed", "scene"}:
        _raise_classified(f"Unsupported strategy `{strategy}`. Available: fixed, scene")

    try:
        manifest = probe_media(video)
        if normalized_strategy == "fixed":
            plan_result = build_fixed_segment_plan(
                video_path=manifest.video_path,
                total_duration_sec=manifest.duration_sec,
                segment_minutes=segment_minutes,
                min_segment_sec=60,
            )
        else:
            scene_provider_name = os.environ.get("VCSUM_SCENE_PROVIDER", "pyscenedetect")
            scene_provider = get_scene_provider(scene_provider_name)
            scene_ranges = scene_provider.run(video_path=Path(manifest.video_path))
            plan_result = build_scene_segment_plan(
                video_path=manifest.video_path,
                total_duration_sec=manifest.duration_sec,
                scene_ranges=scene_ranges,
                fallback_segment_minutes=segment_minutes,
                min_segment_sec=60,
            )
    except (MediaProbeError, SegmenterError) as exc:
        _raise_classified(f"plan failed: {exc}")
    except Exception as exc:  # optional scene plugin failures
        _raise_classified(f"plan failed: {exc}")

    payload = segment_plan_to_dict(plan_result)
    video_payload = manifest_to_dict(manifest)
    output_path = Path("segment_plan.json")
    if run is not None:
        layout = prepare_run_layout(run)
        write_run_manifests(
            run_layout=layout,
            video_manifest=video_payload,
            segment_plan=payload,
        )
        typer.echo(f"Wrote run manifest: {layout.run_manifest_path}")
        typer.echo(f"Wrote video manifest: {layout.video_manifest_path}")
        typer.echo(f"Wrote segment plan: {layout.segment_plan_path}")
        return

    written_path = write_json_atomic(output_path, payload)
    typer.echo(f"Wrote segment plan: {written_path}")


@app.command()
def extract(
    video: Path = typer.Argument(..., help="Local video path."),
    run: Path = typer.Option(Path("runs/demo"), "--run", help="Run directory."),
    max_frames: int = typer.Option(6, "--max-frames", min=1, help="Max frames per segment."),
    segment_minutes: int = typer.Option(
        3,
        "--segment-minutes",
        min=1,
        help="Fixed segment size in minutes.",
    ),
    dry_run: bool = typer.Option(False, "--dry-run", help="Plan only, no side effects."),
) -> None:
    """Extract frames and build segment packages."""
    try:
        manifest = probe_media(video)
        plan_result = build_fixed_segment_plan(
            video_path=manifest.video_path,
            total_duration_sec=manifest.duration_sec,
            segment_minutes=segment_minutes,
            min_segment_sec=60,
        )
    except (MediaProbeError, SegmenterError) as exc:
        _raise_classified(f"extract failed before frame sampling: {exc}")

    layout = prepare_run_layout(run)
    video_payload = manifest_to_dict(manifest)
    segment_payload = segment_plan_to_dict(plan_result)
    write_run_manifests(
        run_layout=layout,
        video_manifest=video_payload,
        segment_plan=segment_payload,
    )

    batch_results: list[dict] = []
    had_errors = False
    for segment in plan_result.segments:
        segment_dir = ensure_directory(layout.segment_root / segment.segment_id)
        batch = sample_segment_frames(
            video_path=Path(manifest.video_path),
            segment=segment,
            segment_dir=segment_dir,
            max_frames=max_frames,
            dry_run=dry_run,
        )
        metadata_path, segment_input_path = build_segment_pack(
            segment_dir=segment_dir,
            segment=segment,
            video_manifest=video_payload,
            frame_batch=batch,
        )
        if batch.error_kind:
            had_errors = True
            update_segment_status(
                run_layout=layout,
                segment_id=segment.segment_id,
                status="extract_failed",
                frame_count=batch.frame_count,
                error_message=batch.error_detail,
                input_hash=_compute_segment_input_hash(segment_dir),
            )
        else:
            update_segment_status(
                run_layout=layout,
                segment_id=segment.segment_id,
                status="packaged",
                frame_count=batch.frame_count,
                error_message=None,
                input_hash=_compute_segment_input_hash(segment_dir),
            )
        batch_payload = frame_batch_to_dict(batch)
        batch_payload["metadata_path"] = str(metadata_path)
        batch_payload["segment_input_path"] = str(segment_input_path)
        batch_results.append(batch_payload)

    frame_manifest = {
        "run_dir": str(layout.run_dir),
        "dry_run": dry_run,
        "max_frames": max_frames,
        "segment_count": len(plan_result.segments),
        "segments": batch_results,
    }
    write_json_atomic(layout.frame_manifest_path, frame_manifest)

    typer.echo(f"Wrote run manifest: {layout.run_manifest_path}")
    typer.echo(f"Wrote segment plan: {layout.segment_plan_path}")
    typer.echo(f"Wrote frame manifest: {layout.frame_manifest_path}")
    if had_errors:
        for batch in batch_results:
            if batch["error_kind"]:
                typer.echo(
                    f"Frame extraction failed for {batch['segment_id']}: "
                    f"{batch['error_kind']} - {batch['error_detail']}",
                    err=True,
                )
        raise typer.Exit(code=1)


@app.command()
def analyze(
    run: Path = typer.Option(Path("runs/demo"), "--run", help="Run directory."),
    segment: str | None = typer.Option(None, "--segment", help="Single segment id."),
    codex: bool = typer.Option(False, "--codex", help="Enable Codex segment analysis."),
    prompt: Path = typer.Option(
        Path("prompts/segment_analyzer.md"),
        "--prompt",
        help="Prompt template file.",
    ),
    codex_bin: str | None = typer.Option(
        None,
        "--codex-bin",
        help="Codex executable path. Defaults to VCSUM_CODEX_BIN or `codex`.",
    ),
    resume: bool = typer.Option(False, "--resume", help="Skip completed valid segments."),
) -> None:
    """Analyze one or more segment packages."""
    if not codex:
        _raise_classified("Pass `--codex` to enable segment analysis.")
    run_layout = prepare_run_layout(Path(run).resolve())
    schema_path = Path("schemas/segment_result.schema.json").resolve()
    repair_prompt_path = Path("prompts/repair_json.md").resolve()
    selected_codex_bin = codex_bin or os.environ.get("VCSUM_CODEX_BIN", "codex")
    if selected_codex_bin.lower().endswith(".py"):
        selected_codex_bin = str(Path(selected_codex_bin).resolve())

    try:
        prompt_text = load_prompt_text(prompt)
        repair_prompt_text = load_prompt_text(repair_prompt_path)
    except Exception as exc:
        _raise_classified(f"failed to load prompt file: {exc}")

    if segment:
        segment_ids = [segment]
    else:
        segment_ids = sorted(item.name for item in run_layout.segment_root.iterdir() if item.is_dir())
    if not segment_ids:
        _raise_classified(f"No segment directories found under: {run_layout.segment_root}")

    success_count = 0
    skip_count = 0
    failed_count = 0

    for segment_id in segment_ids:
        ok, skipped, message = _analyze_single_segment(
            run_layout=run_layout,
            run_dir=Path(run).resolve(),
            segment_id=segment_id,
            prompt_text=prompt_text,
            repair_prompt_text=repair_prompt_text,
            schema_path=schema_path,
            selected_codex_bin=selected_codex_bin,
            resume=resume,
        )
        if ok and skipped:
            skip_count += 1
            typer.echo(message)
        elif ok:
            success_count += 1
            typer.echo(message)
        else:
            failed_count += 1
            typer.echo(classify_error(message).render(), err=True)
            if segment:
                raise typer.Exit(code=1)

    if not segment:
        typer.echo(
            f"Batch analyze summary: success={success_count}, skipped={skip_count}, "
            f"failed={failed_count}, concurrency=1"
        )
    if failed_count > 0:
        raise typer.Exit(code=1)


@app.command()
def merge(
    run: Path = typer.Option(Path("runs/demo"), "--run", help="Run directory."),
    with_codex_merge: bool = typer.Option(
        False,
        "--with-codex-merge",
        help="Enable optional Codex-assisted merge output.",
    ),
    codex_bin: str | None = typer.Option(
        None,
        "--codex-bin",
        help="Codex executable path for optional merge.",
    ),
) -> None:
    """Merge segment results into deterministic reports."""
    try:
        outcome = run_local_merge(run)
    except MergeError as exc:
        _raise_classified(f"merge failed: {exc}")

    typer.echo(f"Wrote timeline: {outcome['timeline_path']}")
    typer.echo(f"Wrote notes: {outcome['notes_path']}")
    typer.echo(f"Wrote segments JSONL: {outcome['segments_jsonl_path']}")
    if outcome["missing_segments"]:
        typer.echo(
            f"Missing segment results: {', '.join(outcome['missing_segments'])}",
            err=True,
        )
    if with_codex_merge:
        selected_codex_bin = codex_bin or os.environ.get("VCSUM_CODEX_BIN", "codex")
        if selected_codex_bin.lower().endswith(".py"):
            selected_codex_bin = str(Path(selected_codex_bin).resolve())
        try:
            summary_path = run_optional_codex_merge(
                run_dir=run,
                codex_bin=selected_codex_bin,
            )
            typer.echo(f"Wrote optional Codex summary: {summary_path}")
        except MergeError as exc:
            _raise_classified(f"optional codex merge failed: {exc}")


@app.command("all")
def all_command(
    video: Path = typer.Argument(..., help="Local video path."),
    run: Path = typer.Option(Path("runs/demo"), "--run", help="Run directory."),
    segment_minutes: int = typer.Option(
        3,
        "--segment-minutes",
        min=1,
        help="Fixed segment size in minutes.",
    ),
    max_frames: int = typer.Option(6, "--max-frames", min=1, help="Max frames per segment."),
    codex: bool = typer.Option(False, "--codex", help="Enable Codex segment analysis."),
    codex_bin: str | None = typer.Option(
        None,
        "--codex-bin",
        help="Codex executable path. Defaults to VCSUM_CODEX_BIN or `codex`.",
    ),
) -> None:
    """Run the planned end-to-end MVP pipeline."""
    typer.echo("Step 1/3: extracting frames and segment packages")
    extract(
        video=video,
        run=run,
        max_frames=max_frames,
        segment_minutes=segment_minutes,
        dry_run=False,
    )

    if not codex:
        typer.echo(
            "Codex analysis is disabled. Segment packages are ready; rerun with "
            "`--codex` or use `vcsum analyze --run ... --codex` to produce summaries."
        )
        return

    typer.echo("Step 2/3: analyzing segments with Codex")
    analyze(
        run=run,
        segment=None,
        codex=True,
        prompt=Path("prompts/segment_analyzer.md"),
        codex_bin=codex_bin,
        resume=True,
    )

    typer.echo("Step 3/3: merging reports")
    merge(run=run, with_codex_merge=False, codex_bin=codex_bin)


@app.command("status")
def status_command(
    run: Path = typer.Option(Path("runs/demo"), "--run", help="Run directory."),
) -> None:
    """Show run status and pending work."""
    run_layout = prepare_run_layout(run)
    summary = query_run_status(run_layout)
    payload = {
        "run_dir": summary.run_dir,
        "cache_db_path": str(run_layout.cache_db_path),
        "total_segments": summary.total_segments,
        "statuses": summary.statuses,
    }
    typer.echo(json.dumps(payload, ensure_ascii=False, indent=2))


@app.command()
def retry(
    run: Path = typer.Option(Path("runs/demo"), "--run", help="Run directory."),
    failed: bool = typer.Option(False, "--failed", help="Retry only failed segments."),
) -> None:
    """Retry failed segment analysis tasks."""
    _ = (run, failed)
    _not_implemented("retry")


@app.command()
def validate(
    run: Path = typer.Option(Path("runs/demo"), "--run", help="Run directory."),
) -> None:
    """Validate segment and merge outputs against schemas."""
    _ = run
    _not_implemented("validate")


def run() -> None:
    """Run the CLI application."""
    app()
