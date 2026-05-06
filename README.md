# VideoSum

VideoSum is a local Python CLI that turns local videos into structured segment
packages, then uses Codex CLI as a segment analyzer.

Current scope is local-first MVP:

- probe local media
- fixed/optional scene strategy plan
- frame extraction + segment package build
- optional Codex analyze with schema validation + bounded repair retry
- resume-safe batch processing
- deterministic local merge outputs

## Start Here

For Codex continuation work, read:

1. `AGENTS.md`
2. `docs/codex/STATUS.md`
3. `docs/codex/PROJECT_PLAN.md`
4. `docs/codex/TASK_QUEUE.md`
5. `docs/codex/VERIFICATION_MATRIX.md`

The GPT Pro source report is preserved in `GPTPro-output.txt`.

## Install

See [install.md](/E:/myproject/VideoSum/install.md).

## Quickstart (Dry-Run)

```powershell
python -m pip install -e .
python -m vcsum init
python -m vcsum doctor
python -m vcsum extract tests/fixtures/videos/short.mp4 --run runs/demo --dry-run
python -m vcsum status --run runs/demo
```

## Important Boundary

- VideoSum does local preprocessing.
- Codex only receives segment packages (markdown/metadata/images/transcript/ocr).
- VideoSum is **not fully offline** when Codex analysis is enabled.
