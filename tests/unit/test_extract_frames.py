from __future__ import annotations

from pathlib import Path

from PIL import Image

from vcsum.models.segment import SegmentItem
from vcsum.pipeline import frame_sampler
from vcsum.pipeline.frame_sampler import FrameCandidate
from vcsum.utils.subprocesses import CommandResult


def test_plan_frame_timestamps_respects_max_frames() -> None:
    timestamps = frame_sampler.plan_frame_timestamps(
        start_sec=0.0,
        end_sec=180.0,
        max_frames=6,
        frame_interval_sec=15,
    )
    assert len(timestamps) == 6
    assert timestamps[0] > 0
    assert timestamps[-1] < 180.0


def test_sample_segment_frames_dry_run_returns_candidates(tmp_path: Path) -> None:
    segment = SegmentItem(
        segment_id="seg_000001",
        start_sec=0.0,
        end_sec=30.0,
        duration_sec=30.0,
    )
    batch = frame_sampler.sample_segment_frames(
        video_path=tmp_path / "video.mp4",
        segment=segment,
        segment_dir=tmp_path / "seg_000001",
        max_frames=6,
        dry_run=True,
    )
    assert batch.error_kind is None
    assert batch.frame_count >= 1
    assert batch.frames[0].relative_path.startswith("frames")


def test_sample_segment_frames_classifies_ffmpeg_failure(tmp_path: Path, monkeypatch) -> None:
    segment = SegmentItem(
        segment_id="seg_000002",
        start_sec=0.0,
        end_sec=10.0,
        duration_sec=10.0,
    )

    def fake_run_command(argv: list[str], timeout_sec: int = 30) -> CommandResult:
        _ = (argv, timeout_sec)
        return CommandResult(
            argv=("ffmpeg",),
            returncode=1,
            stdout="",
            stderr="Invalid data found when processing input",
            elapsed_ms=1,
            error=None,
        )

    monkeypatch.setattr(frame_sampler, "run_command", fake_run_command)
    batch = frame_sampler.sample_segment_frames(
        video_path=tmp_path / "video.mp4",
        segment=segment,
        segment_dir=tmp_path / "seg_000002",
        max_frames=3,
        dry_run=False,
    )
    assert batch.error_kind == "invalid_input"


def test_dedupe_extracted_frames_removes_duplicate_and_low_info(tmp_path: Path) -> None:
    segment_dir = tmp_path / "seg"
    frames_dir = segment_dir / "frames"
    frames_dir.mkdir(parents=True)

    first = frames_dir / "frame_001.jpg"
    second = frames_dir / "frame_002.jpg"
    third = frames_dir / "frame_003.jpg"

    Image.effect_noise((128, 128), 100.0).convert("RGB").save(first, format="JPEG", quality=95)
    second.write_bytes(first.read_bytes())
    Image.new("RGB", (128, 128), color=(80, 80, 80)).save(third, format="JPEG", quality=95)

    candidates = [
        FrameCandidate("f1", 1.0, "frames\\frame_001.jpg"),
        FrameCandidate("f2", 2.0, "frames\\frame_002.jpg"),
        FrameCandidate("f3", 3.0, "frames\\frame_003.jpg"),
    ]
    kept = frame_sampler._dedupe_extracted_frames(segment_dir=segment_dir, frames=candidates)
    assert len(kept) == 1
    assert kept[0].frame_id == "f1"
