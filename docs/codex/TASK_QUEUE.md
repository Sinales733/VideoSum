# VideoSum Task Queue

Status values:

- `[ ]` pending
- `[~]` in progress
- `[x]` done
- `[!]` blocked

Work strictly from top to bottom unless a blocker forces a documented skip.

## Foundation

### [x] 1. Initialize Python Project Skeleton

Goal: create package structure, `pyproject.toml`, minimal `README` wiring, and
module entry points.

Files:

- `pyproject.toml`
- `src/vcsum/__init__.py`
- `src/vcsum/__main__.py`
- `src/vcsum/cli.py`
- initial test layout

Acceptance:

- `python -m vcsum --help` works.
- console script target is defined if packaging is ready.

Tests:

```powershell
python -m vcsum --help
```

Forbidden:

- no video processing
- no Codex calls

### [x] 2. Add Typer CLI Command Skeleton

Goal: add empty but documented commands:

- `init`
- `doctor`
- `probe`
- `plan`
- `extract`
- `analyze`
- `merge`
- `all`
- `status`
- `retry`
- `validate`

Acceptance:

- each command has help and planned options
- commands can return "not implemented" without stack traces

Tests:

```powershell
python -m vcsum --help
python -m vcsum plan --help
```

Forbidden:

- no business logic

### [x] 3. Configuration and Path Module

Goal: implement defaults, config path handling, and run directory creation.

Files:

- `src/vcsum/config.py`
- `src/vcsum/utils/paths.py`

Acceptance:

- `vcsum init` creates `.vcsum/config.toml` and `runs/`
- paths with spaces are handled

Tests:

```powershell
python -m vcsum init
pytest -k config
```

Forbidden:

- no writes to Codex auth or token locations

### [x] 4. Doctor Command

Goal: check local runtime dependencies.

Files:

- `src/vcsum/pipeline/doctor.py`
- `src/vcsum/utils/subprocesses.py`
- `src/vcsum/cli.py`

Acceptance:

- checks Python, ffmpeg, ffprobe, and optional Codex
- reports missing components clearly
- does not read auth files

Tests:

```powershell
python -m vcsum doctor
python -m vcsum doctor --check-codex
pytest -k doctor
```

Forbidden:

- no token reads
- no full environment dump

## Local Media MVP

### [x] 5. ffprobe Media Probe

Goal: call ffprobe and write `video_manifest.json`.

Files:

- `src/vcsum/pipeline/media_probe.py`
- `src/vcsum/models/media.py`
- `src/vcsum/utils/json_io.py`

Acceptance:

- parses duration, resolution, fps, streams
- bad ffprobe output is a clear error

Tests:

```powershell
python -m vcsum probe tests/fixtures/videos/short.mp4
pytest -k probe
```

Forbidden:

- no frame extraction
- no segmentation

### [x] 6. Fixed-Time Segmenter

Goal: generate `segment_plan.json` from duration and fixed strategy.

Files:

- `src/vcsum/pipeline/segmenter.py`
- `src/vcsum/models/segment.py`

Acceptance:

- 30-second video creates one segment
- 5-minute video with 3-minute windows creates two segments
- final short segment is merged according to config

Tests:

```powershell
python -m vcsum plan tests/fixtures/videos/short.mp4 --segment-minutes 3
pytest -k segmenter_fixed
```

Forbidden:

- no speech segmentation
- no scene detection

### [x] 7. Run Manifest and JSON IO

Goal: save `run_manifest.json`, `video_manifest.json`, and `segment_plan.json`
in a stable run directory.

Files:

- `src/vcsum/pipeline/cache_manager.py`
- `src/vcsum/utils/json_io.py`

Acceptance:

- JSON writes are atomic where practical
- run structure is deterministic

Tests:

```powershell
python -m vcsum plan tests/fixtures/videos/short.mp4 --run runs/test-plan
pytest -k json_io
```

Forbidden:

- no SQLite yet

### [x] 8. FFmpeg Frame Extraction

Goal: extract candidate frames per segment.

Files:

- `src/vcsum/pipeline/frame_sampler.py`
- `src/vcsum/utils/subprocesses.py`

Acceptance:

- each normal segment has candidate frames
- ffmpeg errors are logged and classified

Tests:

```powershell
python -m vcsum extract tests/fixtures/videos/short.mp4 --run runs/test-extract --dry-run
pytest -k extract_frames
```

Forbidden:

- no OCR/ASR
- no original-video modification

### [x] 9. Image Scaling and Quality

Goal: use Pillow to enforce `long_edge`, format, and JPEG quality.

Files:

- `src/vcsum/utils/images.py`
- `src/vcsum/pipeline/frame_sampler.py`

Acceptance:

- images do not exceed configured `long_edge`
- low resolution videos are not blindly enlarged beyond the configured limit

Tests:

```powershell
pytest -k images
```

Forbidden:

- no source video modification

### [x] 10. Frame Dedupe and Max Frames

Goal: enforce maximum frame count with simple hashing and even sampling.

Files:

- `src/vcsum/utils/hashing.py`
- `src/vcsum/pipeline/frame_sampler.py`

Acceptance:

- frame count per segment is `<= max_frames`
- duplicate or near-empty frames are reduced by the simple MVP rules

Tests:

```powershell
python -m vcsum extract tests/fixtures/videos/short.mp4 --run runs/test-extract --max-frames 6
pytest -k "hashing or frame_sampler"
```

Forbidden:

- no complex scene detection

### [x] 11. Segment Pack Builder

Goal: create `metadata.json` and human-readable `segment_input.md`.

Files:

- `src/vcsum/pipeline/segment_pack_builder.py`

Acceptance:

- segment input lists frame IDs, timestamps, and paths
- metadata matches files on disk
- package is useful for manual inspection

Tests:

```powershell
python -m vcsum extract tests/fixtures/videos/short.mp4 --run runs/test-pack
pytest -k segment_pack
```

Forbidden:

- no Codex calls

## Codex and Validation

### [x] 12. Segment Result Schema and Validator

Goal: load and validate `schemas/segment_result.schema.json`.

Files:

- `schemas/segment_result.schema.json`
- `src/vcsum/pipeline/result_validator.py`
- `tests/fixtures/sample_segment_result_valid.json`
- `tests/fixtures/sample_segment_result_invalid.json`

Acceptance:

- valid fixture passes
- invalid JSON fails
- schema-invalid JSON fails
- extra fields fail

Tests:

```powershell
pytest -k result_validator
```

Forbidden:

- no prompt changes required

### [x] 13. Codex Runner Subprocess

Goal: construct and execute current local `codex exec` commands.

Files:

- `src/vcsum/pipeline/codex_runner.py`
- `tests/fixtures/fake_codex.py`

Acceptance:

- supports fake Codex executable
- supports prompt, stdin segment input, image files, output schema, output file
- logs redacted command shape and return status
- does not include unsupported `--ask-for-approval`

Tests:

```powershell
pytest -k codex_runner_mock
```

Forbidden:

- no OpenAI API dependency
- no auth file reads

### [x] 14. Single Segment Analyze

Goal: connect CLI analyze command to one segment package.

Files:

- `src/vcsum/cli.py`
- `src/vcsum/pipeline/codex_runner.py`
- `src/vcsum/pipeline/result_validator.py`

Acceptance:

- one segment can produce and validate `segment_result.json`
- failure leaves a validation report or clear status

Tests:

```powershell
python -m vcsum analyze --run runs/demo --segment seg_000001 --codex
pytest -k codex_runner_mock
```

Forbidden:

- no batch processing

### [x] 15. Prompt Template Loading

Goal: load `prompts/segment_analyzer.md` from file.

Files:

- `prompts/segment_analyzer.md`
- prompt loader utility

Acceptance:

- prompt file can be overridden with `--prompt`
- prompt content is not hard-coded in Python

Tests:

```powershell
pytest -k prompt
```

Forbidden:

- no hard-coded long prompt strings in runner

### [x] 16. JSON Repair Retry

Goal: retry invalid Codex output and use `prompts/repair_json.md`.

Files:

- `src/vcsum/pipeline/codex_runner.py`
- `prompts/repair_json.md`

Acceptance:

- invalid JSON mock output enters retry
- repair does not invent facts
- retry count is bounded

Tests:

```powershell
pytest -k retry
```

Forbidden:

- no infinite retry loops

## Resume and Merge

### [x] 17. SQLite Cache v1

Goal: create cache tables for videos, segments, analysis runs, and results.

Files:

- `src/vcsum/pipeline/cache_manager.py`
- `src/vcsum/models/cache.py`

Acceptance:

- `cache.db` is created in run directory
- statuses are queryable

Tests:

```powershell
python -m vcsum status --run runs/demo
pytest -k cache_manager
```

Forbidden:

- no concurrency yet

### [x] 18. Resume Logic

Goal: skip valid completed segments when input hash is unchanged.

Files:

- `src/vcsum/pipeline/cache_manager.py`
- `src/vcsum/cli.py`

Acceptance:

- interrupted run continues from pending segments
- existing valid results are not deleted

Tests:

```powershell
pytest -k resume
```

Forbidden:

- no deletion of previous results

### [x] 19. Multi-Segment Batch

Goal: analyze every pending segment in a run.

Files:

- `src/vcsum/pipeline/*`
- `src/vcsum/cli.py`

Acceptance:

- pending segments are processed
- failed segments are tracked
- default concurrency remains 1

Tests:

```powershell
python -m vcsum analyze --run runs/demo --codex --resume
pytest -k batch
```

Forbidden:

- no high concurrency by default

### [x] 20. Deterministic Local Merge

Goal: generate timeline and JSONL outputs without Codex.

Files:

- `src/vcsum/pipeline/merger.py`
- `src/vcsum/pipeline/report_writer.py`

Acceptance:

- timeline is ordered by segment start time
- missing or failed segments are reported

Tests:

```powershell
python -m vcsum merge --run runs/demo
pytest -k merger
```

Forbidden:

- no complex UI

### [x] 21. Optional Codex Merge

Goal: use `prompts/merger.md` to produce `final_summary.md` when requested.

Files:

- `prompts/merger.md`
- `src/vcsum/pipeline/merger.py`

Acceptance:

- `--with-codex-merge` is optional
- deterministic outputs still exist without Codex merge

Tests:

```powershell
python -m vcsum merge --run runs/demo --with-codex-merge
pytest -k merger
```

Forbidden:

- no mandatory Codex merge

## Hardening

### [x] 22. Unified Error Handling

Goal: classify known errors and print user-friendly messages.

Files:

- `src/vcsum/errors.py`
- `src/vcsum/utils/subprocesses.py`
- `src/vcsum/cli.py`

Acceptance:

- ffmpeg missing, ffprobe failure, no frames, Codex timeout, validation failure,
  optional dependency missing, and Windows quoting issues are classified

Tests:

```powershell
pytest -k errors
```

Forbidden:

- no swallowed exceptions without status

### [x] 23. Fake Codex Fixture

Goal: simulate valid, invalid, schema-invalid, timeout, and non-zero Codex.

Files:

- `tests/fixtures/fake_codex.py`
- `tests/integration/test_codex_runner_mock.py`

Acceptance:

- CI/local tests do not require real Codex

Tests:

```powershell
pytest -k fake_codex
```

Forbidden:

- no network access in fake tests

## Optional Enhancements

### [x] 24. OCR Provider Interface

Goal: add `none` OCR provider and extension point.

Forbidden:

- no default PaddleOCR dependency

### [x] 25. Tesseract OCR Provider

Goal: optional `pytesseract` integration.

Forbidden:

- do not force install

### [x] 26. Transcript Provider and Subtitle Reader

Goal: read external `.srt` and `.vtt`.

Forbidden:

- no faster-whisper yet

### [x] 27. faster-whisper ASR Provider

Goal: optional local ASR with timestamps.

Forbidden:

- do not download large models by default

### [x] 28. Scene Strategy Plugin

Goal: optional PySceneDetect segmentation.

Forbidden:

- do not replace fixed strategy as default

### [x] 29. Documentation and Privacy

Goal: complete user-facing docs.

Files:

- `README.md`
- `install.md`
- `docs/architecture.md`
- `docs/codex_pipeline.md`
- `docs/privacy.md`
- `docs/troubleshooting.md`

Acceptance:

- new user can run dry-run from docs
- docs do not claim Codex is fully offline

### [x] 30. Example Outputs

Goal: add safe sample outputs.

Forbidden:

- no private videos or screenshots
