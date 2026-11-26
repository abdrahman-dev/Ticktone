"""Cozy sound theme: warm, soft, tactile typing."""

from __future__ import annotations

from dataclasses import replace

from ticktone.core.timing import RhythmConfig, TimingConfig
from ticktone.profiles import DEFAULT_PROFILES, SoundProfile
from ticktone.themes.base import ThemeConfig, ThemeEffects

_PROFILE_SETTINGS: dict[str, dict[str, float]] = {
    "sharp": {
        "duration": 0.128,
        "tone_hz": 260.0,
        "noise_mix": 0.16,
        "brightness": 0.42,
        "gain": 0.86,
        "attack": 0.065,
        "release": 0.91,
    },
    "soft": {
        "duration": 0.142,
        "tone_hz": 220.0,
        "noise_mix": 0.20,
        "brightness": 0.32,
        "gain": 0.74,
        "attack": 0.080,
        "release": 0.94,
    },
    "vowel": {
        "duration": 0.156,
        "tone_hz": 235.0,
        "noise_mix": 0.10,
        "brightness": 0.36,
        "gain": 0.80,
        "attack": 0.090,
        "release": 0.96,
    },
    "muted": {
        "duration": 0.130,
        "tone_hz": 205.0,
        "noise_mix": 0.12,
        "brightness": 0.28,
        "gain": 0.70,
        "attack": 0.075,
        "release": 0.90,
    },
    "punctuation": {
        "duration": 0.152,
        "tone_hz": 250.0,
        "noise_mix": 0.15,
        "brightness": 0.40,
        "gain": 0.78,
        "attack": 0.070,
        "release": 0.93,
    },
    "digit": {
        "duration": 0.134,
        "tone_hz": 245.0,
        "noise_mix": 0.14,
        "brightness": 0.38,
        "gain": 0.76,
        "attack": 0.070,
        "release": 0.92,
    },
    "unknown": {
        "duration": 0.124,
        "tone_hz": 210.0,
        "noise_mix": 0.11,
        "brightness": 0.30,
        "gain": 0.66,
        "attack": 0.080,
        "release": 0.90,
    },
}


def _build_profiles() -> dict[str, SoundProfile]:
    """Build warm character profiles with distinct tactile identities."""
    profiles: dict[str, SoundProfile] = {"space": DEFAULT_PROFILES["space"]}
    for name, settings in _PROFILE_SETTINGS.items():
        profiles[name] = replace(DEFAULT_PROFILES[name], **settings)
    return profiles


def _build_config() -> ThemeConfig:
    """Build the complete Cozy theme configuration."""
    return ThemeConfig(
        name="cozy",
        profiles=_build_profiles(),
        timing=TimingConfig(
            leading_silence=0.016,
            trailing_silence=0.095,
            character_gap=0.046,
            word_gap=0.210,
            punctuation_gap=0.320,
        ),
        rhythm=RhythmConfig(amount=0.10, stride=4, period=7),
        effects=ThemeEffects(
            body_gain=1.05,
            resonance_gain=0.85,
            impact_gain=0.70,
            detail_gain=0.60,
            static_texture=0.10,
            decay_scale=1.05,
            variation=0.10,
            randomness=0.06,
        ),
        renderer="cozy",
    )


class Cozy:
    """Warm, soft, tactile sound theme with no user-facing controls."""

    def __init__(self) -> None:
        """Create a deterministic Cozy configuration."""
        self._config = _build_config()

    @property
    def name(self) -> str:
        """Return the stable theme identifier."""
        return self._config.name

    def config(self) -> ThemeConfig:
        """Return the theme configuration."""
        return self._config

    def __repr__(self) -> str:
        """Return a concise developer-friendly representation."""
        return "Cozy()"


__all__ = ["Cozy"]
