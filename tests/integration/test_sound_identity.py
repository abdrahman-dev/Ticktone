"""Integration tests for distinct Natural and RetroHorror sound identities."""

from __future__ import annotations

import itertools
import wave
from pathlib import Path

import numpy as np
import pytest

from ticktone import Ticktone
from ticktone.modes import Natural
from ticktone.themes import RetroHorror

TEXT = "The quick brown fox jumps over the lazy dog."
SPEED = 1.0


def _engines() -> dict[str, Ticktone]:
    """Return every identity used for controlled comparison."""
    return {
        "generic": Ticktone(),
        "mechanical_keyboard": Ticktone(mode=Natural("mechanical_keyboard")),
        "membrane_keyboard": Ticktone(mode=Natural("membrane_keyboard")),
        "typewriter": Ticktone(mode=Natural("typewriter")),
        "terminal": Ticktone(mode=Natural("terminal")),
        "retro_horror_intense": Ticktone(theme=RetroHorror("intense")),
    }


def test_every_identity_is_deterministic() -> None:
    """Separate renderers remain deterministic through the public API."""
    for engine in _engines().values():
        first = engine.generate(TEXT, speed=SPEED)
        second = engine.generate(TEXT, speed=SPEED)
        assert np.array_equal(first.samples, second.samples)


def test_identities_produce_distinct_waveforms() -> None:
    """The selected renderers do not collapse to gain-only variants."""
    outputs = {
        name: engine.generate(TEXT, speed=SPEED) for name, engine in _engines().items()
    }

    for first_name, second_name in itertools.combinations(outputs, 2):
        assert not np.array_equal(
            outputs[first_name].samples, outputs[second_name].samples
        )


def test_natural_and_horror_speeds_remain_compatible() -> None:
    """Per-call pacing works with both renderer families."""
    engines = (
        Ticktone(mode=Natural("mechanical_keyboard")),
        Ticktone(theme=RetroHorror("intense")),
    )

    for engine in engines:
        slow = engine.generate(TEXT, speed=0.5)
        normal = engine.generate(TEXT, speed=SPEED)
        fast = engine.generate(TEXT, speed=2.0)
        assert slow.duration_seconds > normal.duration_seconds > fast.duration_seconds


def test_identity_api_exports_valid_wav(tmp_path: Path) -> None:
    """The documented Natural and Horror API still exports 16-bit mono WAV."""
    for name, engine in _engines().items():
        audio = engine.generate(TEXT, speed=SPEED)
        path = engine.export(audio, tmp_path / f"{name}.wav")

        with wave.open(str(path), "rb") as wav:
            assert wav.getnchannels() == 1
            assert wav.getsampwidth() == 2
            assert wav.getframerate() == audio.sample_rate
            assert wav.getnframes() == audio.samples.size


@pytest.mark.parametrize("renderer_name", sorted(_engines()))
def test_identities_are_safe_at_maximum_speed(renderer_name: str) -> None:
    """Overlapping events stay finite and below the safety ceiling."""
    engine = _engines()[renderer_name]
    audio = engine.generate("TTTTTTTTTT", speed=2.0)
    samples = np.asarray(audio.samples)

    assert np.all(np.isfinite(samples))
    assert 0.0 < audio.peak <= 0.90
    assert int(np.count_nonzero(np.abs(samples) >= 1.0)) == 0
