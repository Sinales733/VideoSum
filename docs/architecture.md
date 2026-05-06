# VideoSum Architecture

## Runtime Boundary

- Local Python pipeline handles media probing, segmentation, frame extraction,
  packaging, caching, retries, and merge outputs.
- Codex CLI is used only as a segment understanding worker.
- Raw video binaries are not passed directly to Codex.

## Main Modules

- `vcsum.cli`: command surface
- `vcsum.pipeline.media_probe`: ffprobe metadata
- `vcsum.pipeline.segmenter`: fixed + optional scene strategy plan
- `vcsum.pipeline.frame_sampler`: frame extraction + image policy + dedupe
- `vcsum.pipeline.segment_pack_builder`: `metadata.json` + `segment_input.md`
- `vcsum.pipeline.codex_runner`: codex exec integration
- `vcsum.pipeline.result_validator`: JSON/schema validation
- `vcsum.pipeline.cache_manager`: run layout + SQLite cache
- `vcsum.pipeline.merger`: deterministic local merge + optional Codex merge

## Data Flow

`video -> probe -> plan -> extract(pack) -> analyze(optional) -> merge`
