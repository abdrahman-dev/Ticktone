"""Sci-Fi sound theme: precise, synthetic terminal typing."""

from __future__ import annotations

from dataclasses import replace

from ticktone.core.timing import RhythmConfig, TimingConfig
from ticktone.profiles import DEFAULT_PROFILES, SoundProfile
from ticktone.themes.base import ThemeConfig, ThemeEffects

_PROFILE_SETTINGS: dict[str, dict[str, float]] = {
    "sharp": {
        "duration": 0.120,
        "tone_hz": 420.0,
        "noise_mix": 0.22,
        "brightness": 0.72,
        "gain": 0.78,
        "attack": 0.040,
        "release": 0.92,
    },
    "soft": {
        "duration": 0.132,
        "tone_hz": 330.0,
        "noise_mix": 0.18,
        "brightness": 0.52,
        "gain": 0.70,
        "attack": 0.050,
        "release": 0.94,
    },
    "vowel": {
        "duration": 0.146,
        "tone_hz": 300.0,
        "noise_mix": 0.12,
        "brightness": 0.48,
        "gain": 0.78,
        "attack": 0.060,
        "release": 0.95,
    },
    "muted": {
        "duration": 0.122,
        "tone_hz": 270.0,
        "noise_mix": 0.10,
        "brightness": 0.40,
        "gain": 0.66,
        "attack": 0.050,
        "release": 0.90,
    },
    "punctuation": {
        "duration": 0.144,
        "tone_hz": 390.0,
        "noise_mix": 0.20,
        "brightness": 0.66,
        "gain": 0.74,
        "attack": 0.040,
        "release": 0.92,
    },
    "digit": {
        "duration": 0.126,
        "tone_hz": 360.0,
        "noise_mix": 0.16,
        "brightness": 0.60,
        "gain": 0.72,
        "attack": 0.040,
        "release": 0.92,
    },
    "unknown": {
        "duration": 0.118,
        "tone_hz": 300.0,
        "noise_mix": 0.12,
        "brightness": 0.45,
        "gain": 0.64,
        "attack": 0.050,
        "release": 0.90,
    },
}


def _build_profiles() -> dict[str, SoundProfile]:
    """Build synthetic character profiles with distinct pulse identities."""
    profiles: dict[str, SoundProfile] = {"space": DEFAULT_PROFILES["space"]}
    for name, settings in _PROFILE_SETTINGS.items():
        profiles[name] = replace(DEFAULT_PROFILES[name], **settings)
    return profiles


def _build_config() -> ThemeConfig:
    """Build the complete Sci-Fi theme configuration."""
    return ThemeConfig(
        name="scifi",
        profiles=_build_profiles(),
        timing=TimingConfig(
            leading_silence=0.012,
            trailing_silence=0.080,
            character_gap=0.040,
            word_gap=0.190,
            punctuation_gap=0.290,
        ),
        rhythm=RhythmConfig(amount=0.06, stride=5, period=11),
        effects=ThemeEffects(
            body_gain=0.95,
            resonance_gain=0.80,
            impact_gain=0.60,
            detail_gain=0.85,
            static_texture=0.06,
            space_mix=0.12,
            decay_scale=0.95,
            variation=0.08,
            randomness=0.04,
        ),
        renderer="scifi",
    )


class SciFi:
    """Precise, atmospheric sound theme with no user-facing controls."""

    def __init__(self) -> None:
        """Create a deterministic Sci-Fi configuration."""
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
        return "SciFi()"


__all__ = ["SciFi"]
