# Troubleshooting

## Common Errors

- `[ffmpeg_missing]`: install FFmpeg and ensure `ffmpeg` is on PATH.
- `[ffprobe_failure]`: input file is invalid or ffprobe output is malformed.
- `[no_frames]`: extract step produced no usable frame files for a segment.
- `[codex_timeout]`: Codex exec exceeded timeout; retry or reduce input size.
- `[validation_failure]`: `segment_result.json` did not pass schema validation.
- `[optional_dependency_missing]`: optional OCR/ASR/scene plugin dependency not installed.
- `[windows_path_quoting]`: check path quoting and run command from repo root.

## Quick Checks

```powershell
python -m vcsum doctor
python -m vcsum status --run runs/demo
```
