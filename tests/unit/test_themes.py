"""Unit tests for reusable sound themes."""

from __future__ import annotations

import numpy as np
import pytest

from ticktone import RhythmConfig
from ticktone.audio import AudioBuffer, AudioConfig, synthesize
from ticktone.core.timing import TimingConfig, apply_timing
from ticktone.mapping import CharacterMapper
from ticktone.profiles import DEFAULT_PROFILES
from ticktone.themes import Cozy, RetroHorror, SciFi, SoundTheme, ThemeEffects

_INTENSITIES = ("subtle", "moderate", "intense")


def _render(
    text: str,
    effects: ThemeEffects | None = None,
    rhythm: RhythmConfig | None = None,
) -> AudioBuffer:
    """Render text directly through the synthesis layer."""
    profiles = DEFAULT_PROFILES
    events = CharacterMapper().map(text)
    timed, total_duration = apply_timing(
        events, profiles, TimingConfig(), rhythm=rhythm
    )
    return synthesize(timed, profiles, AudioConfig(), total_duration, effects)


@pytest.mark.parametrize("intensity", _INTENSITIES)
def test_intensity_config_is_available(intensity: str) -> None:
    """Each supported intensity exposes a complete theme configuration."""
    theme = RetroHorror(intensity)
    config = theme.config()

    assert isinstance(theme, SoundTheme)
    assert theme.name == "retro_horror"
    assert theme.intensity == intensity
    assert config.name == theme.name
    assert set(config.profiles) == set(DEFAULT_PROFILES)
    assert config.effects.drive > 0.0
    assert config.effects.static_texture > 0.0
    assert config.effects.decay_scale > 1.0
    assert config.renderer == "retro_horror"


def test_cozy_config_is_available() -> None:
    """Cozy exposes a complete theme configuration without extra controls."""
    theme = Cozy()
    config = theme.config()

    assert isinstance(theme, SoundTheme)
    assert theme.name == "cozy"
    assert config.name == theme.name
    assert config.renderer == "cozy"
    assert set(config.profiles) == set(DEFAULT_PROFILES)
    assert config.profiles["space"] == DEFAULT_PROFILES["space"]
    assert config.profiles["vowel"].tone_hz > config.profiles["muted"].tone_hz
    assert config.effects.drive == 0.0
    assert config.effects.space_mix == 0.0
    assert config.timing.character_gap > 0.0


def test_scifi_config_is_available() -> None:
    """Sci-Fi exposes a complete theme configuration without extra controls."""
    theme = SciFi()
    config = theme.config()

    assert isinstance(theme, SoundTheme)
    assert theme.name == "scifi"
    assert config.name == theme.name
    assert config.renderer == "scifi"
    assert set(config.profiles) == set(DEFAULT_PROFILES)
    assert config.profiles["space"] == DEFAULT_PROFILES["space"]
    assert config.profiles["sharp"].tone_hz > config.profiles["muted"].tone_hz
    assert config.effects.drive == 0.0
    assert 0.0 < config.effects.space_mix < 1.0
    assert config.effects.detail_gain > 0.0
    assert config.timing.character_gap > 0.0


def test_invalid_intensity_is_rejected() -> None:
    """Unsupported intensity names fail explicitly."""
    with pytest.raises(ValueError, match="Unknown Retro Horror intensity"):
        RetroHorror("extreme")


def test_intensity_name_is_case_insensitive() -> None:
    """Intensity selection is forgiving about capitalization."""
    assert RetroHorror("INTENSE").intensity == "intense"


def test_intensity_scales_effects_and_timing() -> None:
    """Higher intensity consistently increases weight, texture, and spacing."""
    configs = [RetroHorror(level).config() for level in _INTENSITIES]

    drives = [config.effects.drive for config in configs]
    rhythms = [config.rhythm.amount for config in configs]
    character_gaps = [config.timing.character_gap for config in configs]
    word_gaps = [config.timing.word_gap for config in configs]
    decay_scales = [config.effects.decay_scale for config in configs]

    for values in (drives, rhythms, character_gaps, word_gaps, decay_scales):
        assert values == sorted(values)
        assert len(set(values)) == 3


def test_profiles_preserve_character_categories() -> None:
    """Theme profiles keep meaningful differences between categories."""
    profiles = RetroHorror("intense").config().profiles

    assert profiles["sharp"].tone_hz > profiles["muted"].tone_hz
    assert profiles["vowel"].tone_hz > profiles["muted"].tone_hz
    assert profiles["sharp"].noise_mix > profiles["soft"].noise_mix
    assert profiles["punctuation"].duration > 0.0
    assert profiles["space"] == DEFAULT_PROFILES["space"]


def test_rhythm_config_changes_character_gaps() -> None:
    """Theme rhythm settings alter spacing without changing event order."""
    events = CharacterMapper().map("abcdef")
    default_timed, _ = apply_timing(events, DEFAULT_PROFILES, TimingConfig())
    themed_timed, _ = apply_timing(
        events,
        DEFAULT_PROFILES,
        TimingConfig(),
        rhythm=RhythmConfig(amount=0.22),
    )

    default_gaps = [event.gap_before for event in default_timed[1:]]
    themed_gaps = [event.gap_before for event in themed_timed[1:]]
    assert not np.allclose(default_gaps, themed_gaps)
    assert len(set(round(gap, 6) for gap in themed_gaps)) > 1


def test_theme_effects_change_synthesis() -> None:
    """Theme effects alter the rendered signal while staying within limits."""
    effects = RetroHorror("intense").config().effects
    dry = _render("ab")
    wet = _render("ab", effects=effects)

    assert not np.array_equal(dry.samples, wet.samples)
    assert wet.peak <= 0.90 + 1e-6
    assert np.all(np.abs(wet.samples) < 1.0)


def test_theme_effects_validate_ranges() -> None:
    """Invalid theme effects are rejected explicitly."""
    with pytest.raises(ValueError, match="drive"):
        ThemeEffects(drive=1.5)
