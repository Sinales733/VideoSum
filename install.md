# VideoSum Install

## Prerequisites

- Python 3.11+
- FFmpeg + ffprobe available on PATH
- Codex CLI (only needed for `analyze` / optional Codex merge)

## Setup

```powershell
python -m pip install -e .
python -m vcsum --help
```

## Verify Local Runtime

```powershell
python -m vcsum doctor
python -m vcsum doctor --check-codex
```

## First Dry-Run

```powershell
python -m vcsum init
python -m vcsum extract tests/fixtures/videos/short.mp4 --run runs/demo --dry-run
python -m vcsum status --run runs/demo
```
