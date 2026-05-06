# Privacy Notes

## Sensitive Data

- Source videos can contain private content.
- Extracted frames, transcript/OCR text, and metadata should be treated as
  sensitive project artifacts.

## Defaults

- `runs/`, `outputs/`, media files, db files, and auth/token paths are ignored
  by default through `.gitignore`.
- Dry-run can validate pipeline steps without Codex analysis.

## Codex Connectivity

VideoSum is local-first, but Codex analysis is not fully offline. When `--codex`
or `--with-codex-merge` is used, segment-package content is sent to Codex.
