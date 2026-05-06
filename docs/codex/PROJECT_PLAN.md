# VideoSum Detailed Project Plan

Source: `GPTPro-output.txt`

## 1. Goal

Build a local video summarization CLI that prepares video segment packages for
Codex CLI, validates structured segment results, and merges them into useful
Markdown and JSON outputs.

The first useful path is:

```text
doctor
-> probe
-> fixed plan
-> extract frames and segment packages
-> analyze one segment with Codex
-> validate JSON
-> batch and resume
-> merge final report
```

## 2. Non-Goals for MVP

- No public SaaS.
- No multi-user account system.
- No cloud queue.
- No default online video downloader.
- No DRM bypass or unauthorized-content workflows.
- No FastAPI before CLI stability.
- No complex movie or livestream understanding.
- No mandatory OCR, ASR, scene detection, or UI.

## 3. Architecture

The target package is `src/vcsum`.

Core modules:

- `cli.py`: Typer commands and user-facing entry points.
- `config.py`: defaults, config loading, and option merging.
- `constants.py`: supported extensions, default paths, default limits.
- `models/media.py`: ffprobe-derived media models.
- `models/segment.py`: segment plan and segment metadata models.
- `models/result.py`: segment result and validation model helpers.
- `models/cache.py`: SQLite cache models after cache phase.
- `pipeline/input_resolver.py`: local path validation and future input routing.
- `pipeline/media_probe.py`: ffprobe execution and manifest generation.
- `pipeline/segmenter.py`: fixed segmentation first, optional strategies later.
- `pipeline/frame_sampler.py`: ffmpeg frame extraction and selection.
- `pipeline/transcript_provider.py`: subtitle and ASR provider boundary.
- `pipeline/ocr_provider.py`: OCR provider boundary.
- `pipeline/segment_pack_builder.py`: metadata and `segment_input.md`.
- `pipeline/codex_runner.py`: Codex CLI subprocess wrapper.
- `pipeline/result_validator.py`: schema and business validation.
- `pipeline/merger.py`: deterministic merge and optional Codex merge.
- `pipeline/report_writer.py`: Markdown and JSON output files.
- `pipeline/cache_manager.py`: run state, resume, hashes.
- `utils/subprocesses.py`: safe argv-list subprocess execution.
- `utils/paths.py`: Windows-safe path handling.
- `utils/hashing.py`: content and input hashes.
- `utils/images.py`: Pillow image resizing and quality control.
- `utils/timecode.py`: time conversion.
- `utils/json_io.py`: atomic JSON reads/writes.
- `utils/logging.py`: redacted run logs.

Data flow:

```text
video file
-> input_resolver
-> ffprobe / media_probe
-> video_manifest.json
-> segmenter
-> segment_plan.json
-> frame_sampler
-> frames/*.jpg
-> optional transcript_provider
-> optional ocr_provider
-> segment_pack_builder
-> segment_input.md + metadata.json + frames + optional text
-> codex_runner
-> segment_result.json
-> result_validator
-> valid results or retry queue
-> merger
-> outputs/final_summary.md, timeline.md, notes.md, qa_index.json, segments.jsonl
```

## 4. Target Directory Shape

```text
VideoSum/
  README.md
  install.md
  pyproject.toml
  .gitignore
  AGENTS.md

  src/
    vcsum/
      __init__.py
      __main__.py
      cli.py
      config.py
      constants.py
      errors.py
      models/
      pipeline/
      providers/
      utils/

  schemas/
    segment_result.schema.json
    final_summary.schema.json
    run_manifest.schema.json
    segment_plan.schema.json

  prompts/
    segment_analyzer.md
    merger.md
    repair_json.md

  tests/
    unit/
    integration/
    fixtures/

  docs/
    architecture.md
    codex_pipeline.md
    privacy.md
    troubleshooting.md
    prompt_design.md
    codex/

  examples/
    basic/

  runs/
    .gitkeep
```

## 5. Phase Plan

### Phase 0: Environment Doctor

Goal: confirm Python, ffmpeg, ffprobe, Codex CLI, and optional OCR/ASR
dependencies.

Deliverables:

- `vcsum doctor`
- `doctor_report.json`
- clear install hints for missing commands
- optional `--check-codex`, `--check-ocr`, `--check-asr`

Acceptance:

- missing ffmpeg/ffprobe/codex is reported clearly
- Windows PowerShell paths work
- Codex auth files are never read
- `doctor --check-codex` may run `codex --version` and a safe help/smoke path

### Phase 1: Probe and Fixed Segment Plan

Goal: read local video metadata and create a fixed-time `segment_plan.json`.

Deliverables:

- `vcsum probe`
- `vcsum plan`
- `video_manifest.json`
- `segment_plan.json`

Acceptance:

- short 30-second video produces one segment
- 5-minute video with 3-minute window produces two segments
- videos without audio still produce a plan
- bad or unsupported files fail with actionable errors

### Phase 2: Frame Extraction and Segment Package

Goal: create one run directory with segment folders, frames, metadata, and
readable segment input files.

Deliverables:

- `vcsum extract`
- `run_manifest.json`
- segment folders
- `metadata.json`
- `segment_input.md`
- `frames/*.jpg`

Acceptance:

- each normal segment has 3 to 6 candidate frames by default
- paths and timestamps in metadata match actual files
- images respect `long_edge` and JPEG quality settings
- dry-run never calls Codex

### Phase 3: Codex Single Segment Analysis

Goal: analyze exactly one segment package through Codex CLI.

Deliverables:

- `codex_runner`
- `vcsum analyze --segment seg_000001 --codex`
- segment-level Codex logs
- `segment_result.json`

Acceptance:

- command uses current verified Codex flags
- sandbox is read-only by default
- images are passed as files, not embedded in text
- output file is written via `--output-last-message`
- fake Codex test can exercise the path without network or login

### Phase 4: Schema Validation and Repair

Goal: make Codex output stable enough for downstream code.

Deliverables:

- schema loader
- JSON parser
- JSON Schema validation
- evidence reference validation
- retry and repair behavior
- `validation_report.json`

Acceptance:

- invalid JSON is detected
- missing required fields are detected
- extra fields are rejected
- dangling evidence references are detected
- repair prompt may fix format but must not invent facts

### Phase 5: Batch Processing and Resume

Goal: process all pending segments and skip completed valid work.

Deliverables:

- `vcsum analyze --run runs/demo --codex --resume`
- `vcsum status`
- `vcsum retry --failed`
- cache status tracking
- `segments.jsonl`

Acceptance:

- interrupted runs can resume
- valid segments are not reanalyzed when input hash is unchanged
- failed segments can be retried
- default concurrency is 1

### Phase 6: Merge Reports

Goal: merge segment results into final user-facing outputs.

Deliverables:

- `vcsum merge`
- `outputs/final_summary.md`
- `outputs/timeline.md`
- `outputs/notes.md`
- `outputs/qa_index.json`
- `outputs/segments.jsonl`

Acceptance:

- timeline is deterministic and time ordered
- low-confidence or uncertain claims remain marked
- missing segments are reported, not silently hidden
- Codex merge is optional, not required for a basic report

### Phase 7: Optional OCR and ASR

Goal: improve technical video understanding with local text extraction.

Deliverables:

- OCR provider interface
- none provider
- optional Tesseract provider
- transcript provider interface
- subtitle reader
- optional faster-whisper provider

Acceptance:

- absence of OCR/ASR dependencies does not break MVP
- subtitles are preferred over ASR when available
- OCR output references frame IDs
- transcript output includes timestamps

### Phase 8: Local UI or HTML Viewer

Goal: add a local viewing surface after CLI stability.

Deliverables:

- static HTML report first
- optional local Web UI later

Acceptance:

- browsing report requires no upload
- timeline, screenshots, and segment summaries are visible
- UI work does not turn the tool into a public service

## 6. Command Surface

Planned CLI:

```bash
vcsum init
vcsum doctor
vcsum doctor --check-codex
vcsum probe video.mp4 --json --output video_manifest.json
vcsum plan video.mp4 --segment-minutes 3 --strategy fixed
vcsum extract video.mp4 --run runs/demo --max-frames 6 --dry-run
vcsum analyze --run runs/demo --segment seg_000001 --codex
vcsum analyze --run runs/demo --codex --resume
vcsum merge --run runs/demo
vcsum all video.mp4 --run runs/demo --segment-minutes 3 --max-frames 6 --codex
vcsum status --run runs/demo
vcsum retry --run runs/demo --failed
vcsum validate --run runs/demo
```

## 7. Default Configuration

```toml
[video]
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
```

## 8. Key Risks

- Codex CLI flags can change; always check local help in `doctor`.
- `--image` behavior must be tested with fake command construction and one live
  smoke only when the user is ready.
- FFmpeg quoting on Windows must use argv lists.
- Long videos can create too many frames; estimate and require `--yes` above
  thresholds.
- Segment output can be invalid or hallucinated; strict schema and evidence
  validation are required.
- Screenshots may include secrets or private data; dry-run and path redaction
  must be easy to use.

