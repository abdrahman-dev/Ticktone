"""Integration tests for Natural mode generation."""

from __future__ import annotations

import numpy as np
import pytest

from ticktone import Ticktone
from ticktone.modes import CONTROL_NAMES, Natural
from ticktone.themes import RetroHorror

_DEVICES = (
    "mechanical_keyboard",
    "membrane_keyboard",
    "typewriter",
    "terminal",
    "generic",
)


def test_default_engine_matches_explicit_natural_generic() -> None:
    """The standard neutral engine is Natural with the generic preset."""
    default = Ticktone().generate("Hello World")
    explicit = Ticktone(mode=Natural(device="generic")).generate("Hello World")

    assert np.array_equal(default.samples, explicit.samples)


@pytest.mark.parametrize("control", CONTROL_NAMES)
def test_each_natural_control_changes_generated_audio(control: str) -> None:
    """Every exposed control has an independently observable sound effect."""
    text = "TtAa"
    low = Ticktone(mode=Natural(device="custom", **{control: 0.0})).generate(text)
    high = Ticktone(mode=Natural(device="custom", **{control: 1.0})).generate(text)

    assert not np.array_equal(low.samples, high.samples)


@pytest.mark.parametrize("device", _DEVICES)
def test_natural_devices_are_deterministic(device: str) -> None:
    """Each device preset produces repeatable audio."""
    engine = Ticktone(mode=Natural(device=device))
    first = engine.generate("Hello World", speed=0.85)
    second = engine.generate("Hello World", speed=0.85)

    assert np.array_equal(first.samples, second.samples)


def test_custom_natural_controls_are_deterministic() -> None:
    """Customized Natural configurations remain deterministic."""
    mode = Natural(device="custom", pitch=0.7, impact=0.95, variation=0.4)
    engine = Ticktone(mode=mode)
    first = engine.generate("Hello World", speed=0.85)
    second = engine.generate("Hello World", speed=0.85)

    assert np.array_equal(first.samples, second.samples)


def test_generate_speed_works_with_natural_and_horror() -> None:
    """Per-generation pacing is independent of mode and theme selection."""
    natural = Ticktone(mode=Natural(device="typewriter"))
    horror = Ticktone(theme=RetroHorror("moderate"))

    for engine in (natural, horror):
        slow = engine.generate("Hello World", speed=0.5)
        normal = engine.generate("Hello World", speed=1.0)
        fast = engine.generate("Hello World", speed=2.0)
        assert slow.duration_seconds > normal.duration_seconds > fast.duration_seconds


def test_mode_and_theme_are_mutually_exclusive() -> None:
    """Natural controls cannot be mixed into a RetroHorror configuration."""
    with pytest.raises(ValueError, match="Use either mode"):
        Ticktone(mode=Natural(), theme=RetroHorror("intense"))


def test_maxed_natural_controls_are_safe_at_maximum_speed() -> None:
    """Strong settings with overlapping events stay finite and clean."""
    controls = {name: 1.0 for name in CONTROL_NAMES}
    audio = Ticktone(mode=Natural(device="custom", **controls)).generate(
        "TTTTTTTTTT", speed=2.0
    )
    samples = np.asarray(audio.samples)

    assert np.all(np.isfinite(samples))
    assert 0.0 < audio.peak <= 0.90
    assert int(np.count_nonzero(np.abs(samples) >= 1.0)) == 0
