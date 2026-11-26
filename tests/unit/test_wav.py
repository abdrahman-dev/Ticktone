"""Unit tests for WAV export."""

import wave
from pathlib import Path

import numpy as np
import pytest

from ticktone.audio import AudioBuffer, export_wav


def test_export_wav_metadata_and_samples(tmp_path: Path) -> None:
    """Exported files contain the expected PCM header and sample data."""
    samples = np.zeros(4_410, dtype=np.float32)
    samples[100] = 0.5
    audio = AudioBuffer(samples=samples, sample_rate=44_100)

    path = export_wav(audio, tmp_path / "tone.wav")
    assert path.exists()

    with wave.open(str(path), "rb") as wav:
        assert wav.getnchannels() == 1
        assert wav.getsampwidth() == 2
        assert wav.getframerate() == 44_100
        assert wav.getnframes() == 4_410
        pcm = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2")

    assert pcm[100] == pytest.approx(int(round(0.5 * 32_767)), abs=1)


def test_export_rejects_out_of_range_samples(tmp_path: Path) -> None:
    """Clipped buffers are rejected before writing a file."""
    audio = AudioBuffer(samples=np.array([1.5], dtype=np.float32), sample_rate=44_100)
    with pytest.raises(ValueError, match="[-1, 1]"):
        export_wav(audio, tmp_path / "bad.wav")
