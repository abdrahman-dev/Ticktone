"""Standard WAV export for generated audio."""

from __future__ import annotations

import wave
from pathlib import Path

import numpy as np

from ticktone.audio.buffer import AudioBuffer

_PCM16_SCALE = 32_767.0


def export_wav(audio: AudioBuffer, path: str | Path) -> Path:
    """Write mono 16-bit PCM WAV data and return the output path."""
    if not isinstance(audio, AudioBuffer):
        raise TypeError("audio must be an AudioBuffer.")
    if not np.all(np.isfinite(audio.samples)):
        raise ValueError("Audio samples must be finite.")

    peak = audio.peak
    if peak > 1.0 + 1e-6:
        raise ValueError("Audio samples must not exceed the [-1, 1] range.")

    target = Path(path)
    if not target.name:
        raise ValueError("A non-empty output path is required.")
    target.parent.mkdir(parents=True, exist_ok=True)

    pcm = np.rint(np.clip(audio.samples, -1.0, 1.0) * _PCM16_SCALE).astype("<i2")
    with wave.open(str(target), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(audio.sample_rate)
        output.writeframes(pcm.tobytes())

    return target


__all__ = ["export_wav"]
