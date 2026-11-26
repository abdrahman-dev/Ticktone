"""Integration tests for the Cozy theme."""

from __future__ import annotations

import wave
from pathlib import Path

import numpy as np
import pytest

from ticktone import Ticktone
from ticktone.modes import Natural
from ticktone.themes import Cozy, RetroHorror

_TEXT = "The quick brown fox jumps over the lazy dog."


def test_cozy_is_deterministic() -> None:
    """Cozy output is repeatable for representative text structures."""
    engine = Ticktone(theme=Cozy())
    for text in ("Hello World", _TEXT, "Wait... What?!", "Take Me Home"):
        first = engine.generate(text, speed=1.0)
        second = engine.generate(text, speed=1.0)
        assert np.array_equal(first.samples, second.samples)


def test_cozy_is_distinct_from_existing_identities() -> None:
    """Cozy does not reuse the Natural or RetroHorror sound recipe."""
    text = "Hello World"
    cozy = Ticktone(theme=Cozy()).generate(text)
    natural = Ticktone(mode=Natural("mechanical_keyboard")).generate(text)
    horror = Ticktone(theme=RetroHorror("intense")).generate(text)

    assert not np.array_equal(cozy.samples, natural.samples)
    assert not np.array_equal(cozy.samples, horror.samples)


def test_cozy_supports_generation_speed() -> None:
    """Per-call pacing remains unchanged with Cozy."""
    engine = Ticktone(theme=Cozy())
    slow = engine.generate(_TEXT, speed=0.5)
    normal = engine.generate(_TEXT, speed=1.0)
    fast = engine.generate(_TEXT, speed=2.0)

    assert slow.duration_seconds > normal.duration_seconds > fast.duration_seconds


def test_cozy_exports_valid_wav(tmp_path: Path) -> None:
    """Cozy output exports with the standard mono 16-bit format."""
    engine = Ticktone(theme=Cozy())
    audio = engine.generate(_TEXT)
    path = engine.export(audio, tmp_path / "cozy.wav")

    with wave.open(str(path), "rb") as wav:
        assert wav.getnchannels() == 1
        assert wav.getsampwidth() == 2
        assert wav.getframerate() == audio.sample_rate
        assert wav.getnframes() == audio.samples.size


def test_cozy_stays_safe_at_maximum_speed() -> None:
    """Overlapping Cozy events remain finite and below the safety ceiling."""
    audio = Ticktone(theme=Cozy()).generate("TTTTTTTTTT", speed=2.0)
    samples = np.asarray(audio.samples)

    assert np.all(np.isfinite(samples))
    assert 0.0 < audio.peak <= 0.90
    assert int(np.count_nonzero(np.abs(samples) >= 1.0)) == 0


@pytest.mark.parametrize("speed", [0.5, 1.0, 2.0])
def test_cozy_is_deterministic_at_supported_speeds(speed: float) -> None:
    """Renderer variation and pacing remain deterministic at every speed."""
    engine = Ticktone(theme=Cozy())
    first = engine.generate("Take Me Home", speed=speed)
    second = engine.generate("Take Me Home", speed=speed)

    assert np.array_equal(first.samples, second.samples)
