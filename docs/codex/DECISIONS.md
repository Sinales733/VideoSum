# VideoSum Decisions

This file records project decisions extracted from `GPTPro-output.txt` and
adjusted against the current local environment.

## D001: CLI First

Decision: build a local Python CLI MVP before any UI or API.

Reason: the core value is a resumable local pipeline: probe, plan, extract,
analyze, validate, merge. A web server adds state, file security, CORS, task
queue, and lifecycle complexity before the core is proven.

Consequence: do not add FastAPI, Gradio, Electron, Tauri, or a browser extension
until the CLI phases are complete.

## D002: Codex Is a Segment Worker

Decision: Codex reads segment packages, not raw videos.

Allowed Codex inputs:

- `segment_input.md`
- `metadata.json`
- key frame images
- optional `transcript.txt`
- optional `ocr.txt`

Consequence: local Python code must own video parsing, slicing, screenshots,
optional OCR/ASR, validation, and retry state.

## D003: Fixed-Time Segmentation First

Decision: the default MVP segmentation strategy is fixed time windows.

Reason: fixed segmentation is deterministic, easy to test, and does not require
ASR or scene-detection dependencies.

Consequence: speech-based and scene-based strategies are optional later tasks.

## D004: Do Not Physically Cut Video by Default

Decision: segments are time ranges plus extracted frames, not separate
`segment.mp4` files.

Reason: this reduces disk usage, encoding loss, and processing cost.

Consequence: generate media clips only for debug or future optional workflows.

## D005: Strict Segment JSON

Decision: Codex segment output must validate against
`schemas/segment_result.schema.json`.

Reason: strict schema keeps merge code deterministic and makes retries
actionable.

Consequence: reject Markdown fences, extra fields, missing evidence, invalid
time ranges, and dangling `evidence_refs`.

## D006: Fake Codex for Tests

Decision: automated tests must use a fake Codex executable.

Reason: live Codex depends on login, model availability, network behavior, and
private inputs. CI and local tests should not require any of those.

Consequence: `codex_runner` must support `--codex-bin` or equivalent dependency
injection.

## D007: Current Codex CLI Flag Correction

Decision: executable code must not include `--ask-for-approval never` unless a
fresh local help check shows that flag exists.

Evidence from 2026-05-06 local check:

- `codex-cli 0.128.0-alpha.1`
- `codex exec --help` lists `--sandbox`, `--image`, `--output-schema`,
  `--output-last-message`, and `--skip-git-repo-check`
- `--ask-for-approval` is absent

Consequence: the runner should construct commands using verified current flags.
For read-only segment analysis, use `--sandbox read-only` and
`--skip-git-repo-check`. Keep approval behavior as a documented environment
assumption, not an unsupported CLI flag.

## D008: Runs Are Local Artifacts

Decision: `runs/`, `outputs/`, videos, audio files, databases, and auth material
are ignored by default.

Reason: these files can be large, private, or sensitive.

Consequence: samples must use synthetic or explicitly approved fixtures only.

