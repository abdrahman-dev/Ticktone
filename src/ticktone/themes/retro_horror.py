"""Retro Horror sound theme for Ticktone."""

from __future__ import annotations

from dataclasses import replace

from ticktone.core.timing import RhythmConfig, TimingConfig
from ticktone.profiles import DEFAULT_PROFILES, SoundProfile
from ticktone.themes.base import ThemeConfig, ThemeEffects

_INTENSITIES = ("subtle", "moderate", "intense")

_INTENSITY_SETTINGS: dict[str, dict[str, float]] = {
    "subtle": {
        "gain": 0.82,
        "detail": 0.70,
        "duration": 0.92,
        "drive": 0.10,
        "detune": 0.004,
        "wobble": 0.25,
        "static": 0.08,
        "space": 0.10,
        "decay": 1.04,
        "rhythm": 0.12,
        "body": 0.95,
        "resonance": 0.90,
        "impact": 0.85,
        "detail_gain": 0.85,
    },
    "moderate": {
        "gain": 0.92,
        "detail": 1.00,
        "duration": 1.00,
        "drive": 0.24,
        "detune": 0.010,
        "wobble": 0.50,
        "static": 0.16,
        "space": 0.18,
        "decay": 1.18,
        "rhythm": 0.16,
        "body": 1.00,
        "resonance": 1.05,
        "impact": 1.00,
        "detail_gain": 1.00,
    },
    "intense": {
        "gain": 1.00,
        "detail": 1.25,
        "duration": 1.08,
        "drive": 0.40,
        "detune": 0.018,
        "wobble": 0.90,
        "static": 0.26,
        "space": 0.26,
        "decay": 1.34,
        "rhythm": 0.22,
        "body": 1.05,
        "resonance": 1.20,
        "impact": 1.15,
        "detail_gain": 1.20,
    },
}


def _profile(
    name: str,
    settings: dict[str, float],
    *,
    tone_hz: float,
    brightness: float,
    attack: float,
    release: float,
) -> SoundProfile:
    """Return a theme-scaled copy of a default profile."""
    base = DEFAULT_PROFILES[name]
    return replace(
        base,
        duration=base.duration * settings["duration"],
        tone_hz=tone_hz,
        noise_mix=min(0.40, base.noise_mix * settings["detail"]),
        brightness=brightness,
        gain=min(1.0, base.gain * settings["gain"]),
        attack=attack,
        release=release,
    )


def _build_profiles(settings: dict[str, float]) -> dict[str, SoundProfile]:
    """Build the Retro Horror character profiles for an intensity."""
    return {
        "sharp": _profile(
            "sharp",
            settings,
            tone_hz=230.0,
            brightness=0.50,
            attack=0.028,
            release=0.95,
        ),
        "soft": _profile(
            "soft", settings, tone_hz=195.0, brightness=0.36, attack=0.045, release=0.98
        ),
        "vowel": _profile(
            "vowel",
            settings,
            tone_hz=215.0,
            brightness=0.42,
            attack=0.055,
            release=0.99,
        ),
        "muted": _profile(
            "muted",
            settings,
            tone_hz=175.0,
            brightness=0.30,
            attack=0.040,
            release=0.96,
        ),
        "space": DEFAULT_PROFILES["space"],
        "punctuation": _profile(
            "punctuation",
            settings,
            tone_hz=255.0,
            brightness=0.54,
            attack=0.030,
            release=0.97,
        ),
        "digit": _profile(
            "digit",
            settings,
            tone_hz=240.0,
            brightness=0.46,
            attack=0.032,
            release=0.96,
        ),
        "unknown": _profile(
            "unknown",
            settings,
            tone_hz=185.0,
            brightness=0.32,
            attack=0.045,
            release=0.94,
        ),
    }


def _build_config(intensity: str) -> ThemeConfig:
    """Build a complete theme configuration for an intensity."""
    settings = _INTENSITY_SETTINGS[intensity]
    level = _INTENSITIES.index(intensity)

    timing = TimingConfig(
        leading_silence=0.018 + 0.004 * level,
        trailing_silence=0.110 + 0.030 * level,
        character_gap=0.055 + 0.010 * level,
        word_gap=0.240 + 0.045 * level,
        punctuation_gap=0.360 + 0.070 * level,
    )

    effects = ThemeEffects(
        drive=settings["drive"],
        detune=settings["detune"],
        wobble=settings["wobble"],
        body_gain=settings["body"],
        resonance_gain=settings["resonance"],
        impact_gain=settings["impact"],
        detail_gain=settings["detail_gain"],
        static_texture=settings["static"],
        space_mix=settings["space"],
        decay_scale=settings["decay"],
        attack_scale=0.90,
    )

    return ThemeConfig(
        name="retro_horror",
        profiles=_build_profiles(settings),
        timing=timing,
        rhythm=RhythmConfig(amount=settings["rhythm"], stride=3, period=5),
        effects=effects,
        renderer="retro_horror",
    )


class RetroHorror:
    """Dark, degraded mechanical sound theme with three intensity levels."""

    def __init__(self, intensity: str = "moderate") -> None:
        """Create a deterministic Retro Horror configuration."""
        normalized = intensity.casefold()
        if normalized not in _INTENSITY_SETTINGS:
            options = ", ".join(_INTENSITIES)
            raise ValueError(
                f"Unknown Retro Horror intensity: {intensity!r}. Use {options}."
            )
        self._intensity = normalized
        self._config = _build_config(normalized)

    @property
    def name(self) -> str:
        """Return the stable theme identifier."""
        return self._config.name

    @property
    def intensity(self) -> str:
        """Return the selected intensity name."""
        return self._intensity

    def config(self) -> ThemeConfig:
        """Return the theme configuration."""
        return self._config

    def __repr__(self) -> str:
        """Return a concise developer-friendly representation."""
        return f"RetroHorror(intensity={self._intensity!r})"


__all__ = ["RetroHorror"]
