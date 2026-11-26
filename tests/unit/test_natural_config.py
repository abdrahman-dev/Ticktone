"""Unit tests for Natural mode configuration."""

from __future__ import annotations

import pytest

from ticktone.core.timing import RhythmConfig, TimingConfig
from ticktone.modes import CONTROL_NAMES, Natural
from ticktone.profiles import DEFAULT_PROFILES
from ticktone.themes import RetroHorror, ThemeEffects

_DEVICES = (
    "mechanical_keyboard",
    "membrane_keyboard",
    "typewriter",
    "terminal",
    "generic",
    "custom",
)


@pytest.mark.parametrize("device", _DEVICES)
def test_device_presets_are_valid(device: str) -> None:
    """Every documented device preset resolves to the full control set."""
    mode = Natural(device)

    assert mode.device == device
    assert mode.name == "natural"
    assert set(mode.controls) == set(CONTROL_NAMES)


def test_generic_mode_matches_the_established_default() -> None:
    """Natural generic is the neutral baseline for existing behavior."""
    config = Natural().config()

    assert config.name == "natural"
    assert config.profiles == DEFAULT_PROFILES
    assert config.timing == TimingConfig()
    assert config.rhythm == RhythmConfig(amount=0.08, stride=3, period=5)
    assert config.effects == ThemeEffects()
    assert config.renderer == "legacy"


@pytest.mark.parametrize(
    ("device", "renderer"),
    (
        ("generic", "legacy"),
        ("custom", "custom"),
        ("mechanical_keyboard", "mechanical_keyboard"),
        ("membrane_keyboard", "membrane_keyboard"),
        ("typewriter", "typewriter"),
        ("terminal", "terminal"),
    ),
)
def test_device_presets_select_their_renderer(device: str, renderer: str) -> None:
    """Device presets use their own construction recipe, except generic."""
    assert Natural(device).config().renderer == renderer


def test_device_presets_are_distinct() -> None:
    """Presets provide different starting points, not renamed duplicates."""
    presets = (
        "mechanical_keyboard",
        "membrane_keyboard",
        "typewriter",
        "terminal",
        "generic",
    )
    signatures = {
        tuple(Natural(device).controls[name] for name in CONTROL_NAMES)
        for device in presets
    }

    assert len(signatures) == len(presets)


def test_custom_overrides_are_applied() -> None:
    """Explicit controls override the device starting point."""
    mode = Natural(
        device="custom",
        pitch=0.7,
        impact=0.95,
        depth=0.8,
        resonance=0.6,
        noise=0.15,
    )

    assert mode.controls["pitch"] == 0.7
    assert mode.controls["impact"] == 0.95
    assert mode.controls["depth"] == 0.8
    assert mode.controls["resonance"] == 0.6
    assert mode.controls["noise"] == 0.15
    assert mode.controls["brightness"] == 0.5


def test_invalid_device_is_rejected() -> None:
    """Unknown device names fail explicitly."""
    with pytest.raises(ValueError, match="Unknown Natural device"):
        Natural(device="gameboy")


@pytest.mark.parametrize("control", CONTROL_NAMES)
def test_out_of_range_controls_are_rejected(control: str) -> None:
    """Every sound control is bounded to the normalized range."""
    with pytest.raises(ValueError, match=control):
        Natural(device="custom", **{control: 1.5})


def test_non_numeric_control_is_rejected() -> None:
    """Non-numeric control values fail explicitly."""
    with pytest.raises(ValueError, match="impact"):
        Natural(device="custom", impact="loud")  # type: ignore[arg-type]


def test_controls_map_to_independent_configuration_fields() -> None:
    """Natural controls change profiles, timing, and synthesis effects."""
    low = Natural(
        "custom",
        pitch=0.0,
        impact=0.0,
        depth=0.0,
        brightness=0.0,
        resonance=0.0,
        decay=0.0,
        noise=0.0,
        variation=0.0,
        spacing=0.0,
        randomness=0.0,
    ).config()
    high = Natural(
        "custom",
        pitch=1.0,
        impact=1.0,
        depth=1.0,
        brightness=1.0,
        resonance=1.0,
        decay=1.0,
        noise=1.0,
        variation=1.0,
        spacing=1.0,
        randomness=1.0,
    ).config()

    assert high.profiles["sharp"].tone_hz > low.profiles["sharp"].tone_hz
    assert high.profiles["sharp"].noise_mix > low.profiles["sharp"].noise_mix
    assert high.timing.character_gap > low.timing.character_gap
    assert high.rhythm.amount > low.rhythm.amount
    assert high.effects.impact_gain > low.effects.impact_gain
    assert high.effects.body_gain > low.effects.body_gain
    assert high.effects.detail_gain > low.effects.detail_gain
    assert high.effects.resonance_gain > low.effects.resonance_gain
    assert high.effects.decay_scale > low.effects.decay_scale
    assert high.effects.static_texture > low.effects.static_texture
    assert high.effects.variation > low.effects.variation
    assert high.effects.randomness > low.effects.randomness


def test_horror_does_not_inherit_natural_variation_controls() -> None:
    """RetroHorror intensity settings remain separate from Natural controls."""
    effects = RetroHorror("intense").config().effects

    assert effects.variation == 0.0
    assert effects.randomness == 0.0
    assert effects.drive > 0.0
