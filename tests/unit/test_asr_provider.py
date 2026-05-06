from __future__ import annotations

from pathlib import Path

import pytest

from vcsum.providers.asr import get_asr_provider


def test_none_asr_provider_returns_empty(tmp_path: Path) -> None:
    provider = get_asr_provider("none")
    assert provider.run(audio_path=tmp_path / "audio.wav") == []


def test_faster_whisper_requires_explicit_model_path(tmp_path: Path) -> None:
    provider = get_asr_provider("faster_whisper")
    with pytest.raises(RuntimeError):
        provider.run(audio_path=tmp_path / "audio.wav")
