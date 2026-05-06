# Verification Matrix

Use this file to decide when a task is actually complete.

## Baseline Checks

Run these when relevant files exist:

```powershell
python --version
python -m vcsum --help
vcsum --help
pytest
```

If no package exists yet, use the narrower command from the active task.

## Local Tool Checks

Doctor implementation should check:

```powershell
python --version
ffmpeg -version
ffprobe -version
codex --version
codex exec --help
```

Do not read Codex auth files. Do not print full environment variables.

## Codex CLI Contract

The runner must be tested at three levels:

1. Command construction unit tests.
2. Fake Codex integration tests.
3. Optional live smoke only when explicitly requested or when the user provides
   a safe sample segment package.

Current verified help shape on 2026-05-06:

```text
codex exec --sandbox read-only
codex exec --skip-git-repo-check
codex exec --image <FILE>
codex exec --output-schema <FILE>
codex exec --output-last-message <FILE>
```

Do not use `--ask-for-approval never` unless current help later shows it.

## Phase Gates

| Phase | Required Verification |
| --- | --- |
| 0 doctor | `vcsum doctor`, `pytest -k doctor` |
| 1 probe/plan | `vcsum probe`, `vcsum plan`, `pytest -k "probe or segmenter_fixed"` |
| 2 extract | `vcsum extract ... --dry-run`, `pytest -k extract_frames` |
| 3 single analyze | fake Codex test, `pytest -k codex_runner_mock` |
| 4 validation | valid and invalid fixtures, `pytest -k result_validator` |
| 5 resume | interrupted/skip simulation, `pytest -k resume` |
| 6 merge | fixture segment results, `pytest -k merger` |
| 7 OCR/ASR | optional dependency missing tests plus provider tests |
| 8 HTML/UI | render command plus browser or static file inspection |

## Test Fixture Plan

Required fixtures:

- very short synthetic video
- 5-minute synthetic or generated test video
- sample valid `segment_result.json`
- sample invalid JSON text
- sample schema-invalid JSON
- fake Codex executable with valid, invalid, timeout, and non-zero modes

No private videos should be committed.

## Done Definition

A task is done when:

- the stated files are implemented or updated
- the behavior matches the task acceptance criteria
- the relevant verification command has been run
- failures are classified as implementation, environment, dependency, or old
  missing project state
- `docs/codex/STATUS.md` and `docs/codex/TASK_QUEUE.md` are updated

