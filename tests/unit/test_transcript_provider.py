from __future__ import annotations

from pathlib import Path

from vcsum.providers.transcript import get_transcript_provider, load_subtitle_file


def test_load_srt_file(tmp_path: Path) -> None:
    srt = tmp_path / "demo.srt"
    srt.write_text(
        "1\n00:00:00,000 --> 00:00:02,000\nHello world\n\n2\n00:00:02,500 --> 00:00:03,000\nNext line\n",
        encoding="utf-8",
    )
    lines = load_subtitle_file(srt)
    assert len(lines) == 2
    assert lines[0].text == "Hello world"
    assert lines[1].start_sec == 2.5


def test_load_vtt_file(tmp_path: Path) -> None:
    vtt = tmp_path / "demo.vtt"
    vtt.write_text(
        "WEBVTT\n\n00:00:00.000 --> 00:00:01.000\nFirst\n\n00:00:01.000 --> 00:00:02.000\nSecond\n",
        encoding="utf-8",
    )
    lines = load_subtitle_file(vtt)
    assert len(lines) == 2
    assert lines[0].text == "First"


def test_none_transcript_provider_returns_empty(tmp_path: Path) -> None:
    provider = get_transcript_provider("none")
    assert provider.run(subtitle_path=tmp_path / "x.srt") == []
