# Codex Pipeline Contract

## Codex Input

Codex only sees segment package artifacts:

- `segment_input.md`
- `metadata.json`
- `frames/*.jpg|png`
- optional `transcript.txt`
- optional `ocr.txt`

## Codex Output

- `segment_result.json` (schema-validated)

## Safety Rules

- Do not pass raw `.mp4/.mkv/.webm/.mov` binaries to Codex.
- Use fake-codex tests for CI/local automated verification.
- Do not read or persist Codex auth/token files in project code.
