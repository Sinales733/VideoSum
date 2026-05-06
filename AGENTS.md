# VideoSum Codex Project Instructions

This file is the project-level operating contract for Codex work in
`E:\myproject\VideoSum`.

## Startup Order

Every new Codex session working on this project must read these files first:

1. `AGENTS.md`
2. `docs/codex/STATUS.md`
3. `docs/codex/DECISIONS.md`
4. `docs/codex/PROJECT_PLAN.md`
5. `docs/codex/TASK_QUEUE.md`
6. `docs/codex/VERIFICATION_MATRIX.md`
7. `GPTPro-output.txt` when source detail is needed

After reading, inspect the live workspace before editing:

```powershell
Get-Location
git status --short
Get-ChildItem -Force
```

If this directory is still not a git repository, continue without git-only
assumptions. Do not initialize git, commit, push, reset, clean, or restore
unless the user explicitly asks.

## Current Local Facts

Recorded on 2026-05-06:

- The workspace initially contained only `GPTPro-output.txt`.
- `git status` reported that this is not a git repository.
- `rg.exe` failed with `Access is denied` in this session. Prefer `rg` when it
  works, but use PowerShell `Get-ChildItem` and `Select-String` as fallback.
- `codex --version` returned `codex-cli 0.128.0-alpha.1`.
- `codex exec --help` exposes `--sandbox`, `--image`, `--output-schema`,
  `-o/--output-last-message`, and `--skip-git-repo-check`.
- This local `codex exec` help did not expose `--ask-for-approval`. Do not copy
  the GPT Pro report's `--ask-for-approval never` flag into executable code
  unless a later local help check proves it exists.
- `--image` accepts image file arguments. Prefer repeated/separate file
  arguments rather than a comma-separated string unless verified.

## Product Boundary

VideoSum is a personal local CLI tool for summarizing local video files through
Codex-compatible segment packages.

MVP scope:

- Local video files only: `.mp4`, `.mkv`, `.webm`, `.mov`.
- Python 3.11+ CLI.
- FFmpeg/ffprobe for local media work.
- Fixed-time segmentation first.
- Frame extraction and readable segment packages.
- Codex CLI is only a segment understanding worker.
- Strict JSON Schema validation for segment results.
- Resume-safe batch processing.
- Deterministic Markdown report merge before optional Codex merge.

Out of MVP scope:

- Public SaaS.
- Multi-user backend.
- FastAPI server before CLI stability.
- Browser extension.
- Online video downloading.
- DRM or unauthorized content handling.
- Cloud queues or high concurrency.
- Treating Codex as fully offline.

## Codex Responsibility Boundary

Codex must not be asked to parse raw video binaries. Codex receives only:

```text
segment_input.md
metadata.json
frames/*.jpg or frames/*.png
optional transcript.txt
optional ocr.txt
```

Codex returns:

```text
segment_result.json
```

Local Python code owns probing, planning, frame extraction, optional OCR/ASR,
cache state, retries, validation, and report writing.

## Security Rules

- Never read, copy, print, commit, or log `~/.codex/auth.json`,
  `%USERPROFILE%\.codex\auth.json`, API keys, token files, or full environment
  variables.
- Do not store Codex login state in project files.
- Do not commit videos, audio, run artifacts, databases, screenshots from
  private videos, or raw Codex logs unless the user explicitly approves.
- Logs may record command shape, return codes, elapsed time, prompt/schema/input
  hashes, and redacted paths.
- Logs must not record token values, complete env dumps, or unnecessary user
  home paths.
- `--dry-run` and `--local-only` behavior must remain first-class.

## Implementation Discipline

- Work one task at a time from `docs/codex/TASK_QUEUE.md`.
- Before editing, read the target files and nearest tests or planned tests.
- Keep each task small enough to verify independently.
- Do not jump ahead to OCR, ASR, scene detection, UI, or FastAPI before the CLI
  MVP is stable.
- Prefer standard library plus the planned dependencies. Do not add heavy
  optional dependencies as mandatory MVP dependencies.
- Use `subprocess` with argv lists. Do not build shell strings for ffmpeg,
  ffprobe, or codex calls.
- Keep Windows path behavior explicit; tests should cover spaces in paths where
  practical.
- Keep prompt templates in `prompts/`; do not hard-code long prompts in Python.
- Keep JSON schemas in `schemas/`; validators must load schema files.
- Use fake Codex fixtures for tests. Do not require live Codex calls in CI or
  normal automated tests.

## Status Discipline

After each completed task:

1. Update `docs/codex/STATUS.md`.
2. Mark the task status in `docs/codex/TASK_QUEUE.md`.
3. Record exact verification commands and results.
4. Record any skipped validation and why.

If a task cannot be completed unattended, stop only for a real blocker:

- A destructive or irreversible action would be required.
- A secret, login token, or private video would need to be exposed.
- The dependency or platform behavior contradicts the plan and no conservative
  fallback is safe.
- The user explicitly asked for approval before that class of work.

Routine design gaps should be resolved from the plan, the report, existing
files, and conservative engineering judgment.

