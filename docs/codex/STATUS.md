# VideoSum Status

Last updated: 2026-05-06

## Current State

- Source report read: `GPTPro-output.txt`.
- Project implementation has started.
- Anchor files have been generated so future Codex sessions can continue
  unattended from repository files instead of chat-only context.
- This directory was not a git repository when inspected.
- `rg.exe` was unavailable due to `Access is denied`; PowerShell fallback was
  used.
- Local Codex CLI was checked:
  - `codex --version`: `codex-cli 0.128.0-alpha.1`
  - `codex exec --help` includes `--sandbox`, `--image`, `--output-schema`,
    `--output-last-message`, and `--skip-git-repo-check`
  - `--ask-for-approval` was not present in local help

## Manual Smoke Check (2026-05-06)

- Added `videos/README.md` as the recommended user-video drop location.
- Implemented the `vcsum all` command as:
  - extract frames and segment packages
  - optionally analyze with Codex
  - merge deterministic outputs
- Added `--codex-bin` to `vcsum all` for fake-Codex and alternate-Codex testing.
- Added `--segment-minutes` to `vcsum extract` so `vcsum all` can pass through
  the selected fixed-window size.
- Changed captured subprocess output to `encoding="utf-8", errors="replace"`
  in `codex_runner` and shared subprocess helpers to avoid Windows GBK decode
  noise from Codex/ffmpeg output.
- Verification:
  - `python -m vcsum doctor` -> passed for Python, ffmpeg, ffprobe
  - `python -m vcsum all tests/fixtures/videos/short.mp4 --run runs/user-smoke-all --codex --codex-bin tests/fixtures/fake_codex.py` -> passed
  - `python -m vcsum status --run runs/user-smoke-all` -> `analyzed: 1`
  - `python -m vcsum all tests/fixtures/videos/short.mp4 --run runs/user-smoke-live --codex` -> passed with real Codex but exposed Windows decode noise before the encoding fix
  - `python -m vcsum all tests/fixtures/videos/short.mp4 --run runs/user-smoke-live-utf8 --codex` -> passed with real Codex after the encoding fix
  - `pytest` -> `62 passed`

## Latest Update (Tasks 1-30 Complete)

- Completed Task 1: Python project skeleton initialized.
- Created:
  - `pyproject.toml`
  - `src/vcsum/__init__.py`
  - `src/vcsum/__main__.py`
  - `src/vcsum/cli.py`
  - `tests/unit/test_cli_help.py`
  - `tests/integration/.gitkeep`
  - `tests/fixtures/.gitkeep`
- Updated:
  - `README.md` with editable-install bootstrap notes for `src/` layout.
- Verification:
  - `python -m pip install -e .` -> passed
  - `python -m pip install pytest` -> passed
  - `python -m vcsum --help` -> passed
  - `python -m vcsum plan --help` -> passed
  - `python -m vcsum doctor` -> passed (`not implemented` stub, no stack trace)
  - `python -m vcsum init` -> passed (created `.vcsum/config.toml` and `runs/`)
  - `python -m vcsum init --config "tmp space\\.vcsum\\config.toml" --run-dir "tmp space\\runs dir"` -> passed (space-path validation)
  - `pytest -k config -q` -> passed (`2 passed`)
  - `python -m pytest -q tests/unit/test_cli_help.py` -> passed (`1 passed`)
  - `python -m vcsum doctor` -> passed
  - `python -m vcsum doctor --check-codex` -> passed
  - `pytest -k doctor -q` -> passed (`3 passed`)
  - `python -m vcsum probe tests/fixtures/videos/short.mp4` -> passed
  - `pytest -k probe -q` -> passed (`3 passed`)
  - `python -m vcsum plan tests/fixtures/videos/short.mp4 --segment-minutes 3` -> passed
  - `pytest -k segmenter_fixed -q` -> passed (`3 passed`)
  - `python -m vcsum plan tests/fixtures/videos/short.mp4 --run runs/test-plan` -> passed
  - `pytest -k json_io -q` -> passed (`2 passed`)
  - `python -m vcsum extract tests/fixtures/videos/short.mp4 --run runs/test-extract --dry-run` -> passed
  - `pytest -k extract_frames -q` -> passed (`3 passed`)
  - `pytest -k images -q` -> passed (`2 passed`)
  - `python -m vcsum extract tests/fixtures/videos/short.mp4 --run runs/test-extract-real --max-frames 3` -> passed
  - `python -m vcsum extract tests/fixtures/videos/short.mp4 --run runs/test-extract --max-frames 6` -> passed
  - `pytest -k "hashing or frame_sampler" -q` -> passed (`2 passed`)
  - `python -m vcsum extract tests/fixtures/videos/short.mp4 --run runs/test-pack` -> passed
  - `pytest -k segment_pack -q` -> passed (`1 passed`)
  - `pytest -k result_validator -q` -> passed (`4 passed`)
  - `pytest -k codex_runner_mock -q` -> passed (`3 passed`)
  - `python -m vcsum analyze --run runs/demo --segment seg_000001 --codex` with
    `VCSUM_CODEX_BIN=tests/fixtures/fake_codex.py` and
    `FAKE_CODEX_MODE=schema_valid` -> passed
  - `pytest -k codex_runner_mock -q` -> passed (`3 passed`, post-analyze recheck)
  - `pytest -k prompt -q` -> passed (`2 passed`)
  - `pytest -k retry -q` -> passed (`2 passed`)
  - `python -m vcsum analyze --run runs/demo --segment seg_000001 --codex` with
    `FAKE_CODEX_MODE=retry_once` -> passed (`attempts=2`)
  - `python -m vcsum status --run runs/demo` -> passed
  - `python -m vcsum extract tests/fixtures/videos/short.mp4 --run runs/demo --dry-run` -> passed
  - `python -m vcsum status --run runs/demo` -> passed (`statuses` query returned segment rows)
  - `pytest -k cache_manager -q` -> passed (`1 passed`)
  - `python -m vcsum analyze --run runs/demo --segment seg_000001 --codex --resume` with fake-codex -> passed (skip path)
  - `pytest -k resume -q` -> passed (`1 passed`)
  - `python -m vcsum analyze --run runs/demo --codex --resume` with fake-codex -> passed
  - `pytest -k batch -q` -> passed (`1 passed`)
  - `python -m vcsum merge --run runs/demo` -> passed
  - `pytest -k merger -q` -> passed (`1 passed`)
  - `python -m vcsum merge --run runs/demo --with-codex-merge` with fake-codex -> passed
  - `pytest -k merger -q` -> passed (`2 passed` after optional merge coverage)
  - `pytest -k errors -q` -> passed (`7 passed`)
  - `pytest -k fake_codex -q` -> passed (`5 passed`)
  - `pytest -k ocr_provider -q` -> passed (`2 passed`)
  - `pytest -k ocr_provider -q` -> passed (`3 passed` after tesseract extension)
  - `pytest -k transcript_provider -q` -> passed (`3 passed`)
  - `pytest -k asr_provider -q` -> passed (`2 passed`)
  - `pytest -k scene_provider -q` -> passed (`3 passed`)
  - `python -m vcsum extract tests/fixtures/videos/short.mp4 --run runs/docs-dryrun --dry-run` -> passed
  - docs check: "not fully offline" statement present in `README.md` and `docs/privacy.md`
  - synthetic examples created under `examples/basic/outputs`
- Task 2 completed:
  - Added CLI skeleton commands: `init`, `doctor`, `probe`, `plan`, `extract`,
    `analyze`, `merge`, `all`, `status`, `retry`, `validate`
  - All commands currently return explicit "not implemented" stubs by design
- Task 3 completed:
  - Added `src/vcsum/config.py` and `src/vcsum/utils/paths.py`
  - Wired `vcsum init` to create config and run directories
  - Added tests in `tests/unit/test_config.py`
- Task 4 completed:
  - Added `src/vcsum/utils/subprocesses.py`
  - Added `src/vcsum/pipeline/doctor.py`
  - Wired `vcsum doctor` to real dependency checks with clear pass/fail output
  - Added tests in `tests/unit/test_doctor.py`
- Task 5 completed:
  - Added `src/vcsum/models/media.py`
  - Added `src/vcsum/utils/json_io.py`
  - Added `src/vcsum/pipeline/media_probe.py`
  - Wired `vcsum probe` to run ffprobe and write `video_manifest.json`
  - Added synthetic fixture `tests/fixtures/videos/short.mp4`
  - Added tests in `tests/unit/test_probe.py`
- Task 6 completed:
  - Added `src/vcsum/models/segment.py`
  - Added `src/vcsum/pipeline/segmenter.py`
  - Wired `vcsum plan` to fixed-time segmentation output
  - Added tests in `tests/unit/test_segmenter_fixed.py`
- Task 7 completed:
  - Added `src/vcsum/pipeline/cache_manager.py`
  - Extended `vcsum plan --run` to write `run_manifest.json`,
    `video_manifest.json`, and `segment_plan.json`
  - Added tests in `tests/unit/test_json_io.py`
- Task 8 completed:
  - Added `src/vcsum/pipeline/frame_sampler.py`
  - Wired `vcsum extract` to produce run-level `frame_manifest.json`
  - Added ffmpeg error classification in frame sampling
  - Added tests in `tests/unit/test_extract_frames.py`
- Task 9 completed:
  - Added `src/vcsum/utils/images.py`
  - Applied image policy enforcement in frame sampling (`long_edge`, JPEG quality)
  - Added tests in `tests/unit/test_images.py`
- Task 10 completed:
  - Added `src/vcsum/utils/hashing.py`
  - Added duplicate and low-information frame reduction in frame sampling
  - Added tests in `tests/unit/test_hashing.py`
- Task 11 completed:
  - Added `src/vcsum/pipeline/segment_pack_builder.py`
  - Extended `vcsum extract` to write `metadata.json` and `segment_input.md` per segment
  - Added tests in `tests/unit/test_segment_pack.py`
- Task 12 completed:
  - Added `src/vcsum/pipeline/result_validator.py`
  - Added fixtures:
    - `tests/fixtures/sample_segment_result_valid.json`
    - `tests/fixtures/sample_segment_result_invalid.json`
  - Added tests in `tests/unit/test_result_validator.py`
- Task 13 completed:
  - Added `src/vcsum/pipeline/codex_runner.py`
  - Added `tests/fixtures/fake_codex.py`
  - Added integration tests in `tests/integration/test_codex_runner_mock.py`
  - Verified command construction uses current local flags and excludes unsupported
    `--ask-for-approval`
- Task 14 completed:
  - Wired `vcsum analyze` single-segment path through `codex_runner`
  - Added result validation via `result_validator`
  - On failure, writes `validation_report.json` with execution/validation status
- Task 15 completed:
  - Added `src/vcsum/utils/prompt_loader.py`
  - Updated `vcsum analyze` to load prompt from `prompts/segment_analyzer.md`
  - Added `--prompt` override option
  - Added tests in `tests/unit/test_prompt_loader.py`
- Task 16 completed:
  - Added bounded repair-retry flow in `src/vcsum/pipeline/codex_runner.py`
  - Reused `prompts/repair_json.md` in analyze repair path
  - Extended fake codex with retry simulation mode
  - Added tests in `tests/unit/test_retry.py`
- Task 17 completed:
  - Added `src/vcsum/models/cache.py`
  - Added SQLite schema and status APIs in `src/vcsum/pipeline/cache_manager.py`
  - Wired extract/analyze/status commands to cache state
  - Added tests in `tests/unit/test_cache_manager.py`
- Task 18 completed:
  - Added segment `input_hash` persistence in cache
  - Added resume skip decision (`status == analyzed` + matching `input_hash` + existing result)
  - Enabled `analyze --resume` for safe single-segment skip
  - Added tests in `tests/unit/test_resume.py`
- Task 19 completed:
  - Enabled multi-segment batch analyze when `--segment` is omitted
  - Kept sequential processing (`concurrency=1`) for MVP default
  - Added tests in `tests/unit/test_batch.py`
- Task 20 completed:
  - Added `src/vcsum/pipeline/merger.py`
  - Added `src/vcsum/pipeline/report_writer.py`
  - Wired `vcsum merge` deterministic local output path
  - Added tests in `tests/unit/test_merger.py`
- Task 21 completed:
  - Added optional Codex merge in `src/vcsum/pipeline/merger.py`
  - Enabled `vcsum merge --with-codex-merge` path in CLI
  - Kept deterministic local merge outputs as mandatory baseline
- Task 22 completed:
  - Added `src/vcsum/errors.py` unified error classifier
  - Added subprocess error-kind tagging in `src/vcsum/utils/subprocesses.py`
  - Updated CLI to emit classified user-facing errors
  - Added tests in `tests/unit/test_errors.py`
- Task 23 completed:
  - Expanded `tests/fixtures/fake_codex.py` modes: valid, invalid_json,
    schema_valid, schema_invalid, timeout, nonzero, retry_once
  - Added integration tests in `tests/integration/test_fake_codex.py`
  - Added timeout handling in `src/vcsum/pipeline/codex_runner.py`
- Task 24 completed:
  - Added OCR provider interface in `src/vcsum/providers/ocr.py`
  - Added default `none` provider implementation and provider resolver
  - Added tests in `tests/unit/test_ocr_provider.py`
- Task 25 completed:
  - Added optional `tesseract` OCR provider implementation
  - Kept lazy optional dependency behavior (no forced install)
  - Extended OCR provider tests for resolver coverage
- Task 26 completed:
  - Added transcript provider interface in `src/vcsum/providers/transcript.py`
  - Added `.srt` and `.vtt` subtitle parsing support
  - Added tests in `tests/unit/test_transcript_provider.py`
- Task 27 completed:
  - Added optional ASR provider interface in `src/vcsum/providers/asr.py`
  - Added `faster_whisper` adapter with explicit model-path requirement
  - Added tests in `tests/unit/test_asr_provider.py`
- Task 28 completed:
  - Added scene provider interface in `src/vcsum/providers/scene.py`
  - Added optional PySceneDetect adapter
  - Extended `plan --strategy scene` with plugin path (default fixed remains unchanged)
  - Added tests in `tests/unit/test_scene_provider.py`
- Task 29 completed:
  - Updated `README.md`
  - Added `install.md`
  - Added `docs/architecture.md`
  - Added `docs/codex_pipeline.md`
  - Added `docs/privacy.md`
  - Added `docs/troubleshooting.md`
- Task 30 completed:
  - Added synthetic example outputs under `examples/basic/`
  - Confirmed examples include no private media/screenshot artifacts

## Generated Anchors

- `AGENTS.md`
- `README.md`
- `.gitignore`
- `docs/codex/CODEX_LONGRUN_PROMPT.md`
- `docs/codex/STARTUP_PROMPT.md`
- `docs/codex/PROJECT_PLAN.md`
- `docs/codex/TASK_QUEUE.md`
- `docs/codex/DECISIONS.md`
- `docs/codex/VERIFICATION_MATRIX.md`
- `prompts/segment_analyzer.md`
- `prompts/merger.md`
- `prompts/repair_json.md`
- `schemas/segment_result.schema.json`

## Next Work Item

Task queue complete through Item 30.

## Open Assumptions

- Python 3.11+ should be the baseline.
- Typer is the planned CLI layer.
- FFmpeg and ffprobe are external runtime dependencies checked by
  `vcsum doctor`.
- Live Codex calls are not required for automated tests; use fake Codex fixtures.
- The exact `codex exec` command shape must be built from current local help,
  not blindly copied from the GPT Pro report.
