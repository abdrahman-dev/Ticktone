"""Sound profile definitions for Ticktone.

Profiles describe intent (duration, body frequency, detail, envelope, gain) and
are independent of the synthesis implementation.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SoundProfile:
    """Configurable characteristics for one class of character.

    ``tone_hz`` is the low-mid body frequency. ``noise_mix`` controls the amount
    of subtle filtered impact detail, not a dominant noise layer. ``brightness``
    shapes the short resonance and detail cutoff. ``attack`` and ``release`` are
    fractions of the event duration used by the synthesizer envelope.
    """

    name: str
    duration: float
    tone_hz: float
    noise_mix: float
    brightness: float
    gain: float
    attack: float
    release: float

    def __post_init__(self) -> None:
        """Validate profile values explicitly."""
        if not self.name:
            raise ValueError("Sound profile name must not be empty.")
        if self.duration < 0:
            raise ValueError("Sound profile duration must be non-negative.")
        if self.tone_hz < 0:
            raise ValueError("Sound profile tone_hz must be non-negative.")
        for field_name in ("noise_mix", "brightness", "gain", "attack", "release"):
            value = getattr(self, field_name)
            if not 0.0 <= value <= 1.0:
                raise ValueError(f"Sound profile {field_name} must be between 0 and 1.")


DEFAULT_PROFILES: dict[str, SoundProfile] = {
    "sharp": SoundProfile(
        name="sharp",
        duration=0.125,
        tone_hz=320.0,
        noise_mix=0.20,
        brightness=0.58,
        gain=0.95,
        attack=0.030,
        release=0.90,
    ),
    "soft": SoundProfile(
        name="soft",
        duration=0.140,
        tone_hz=270.0,
        noise_mix=0.16,
        brightness=0.30,
        gain=0.68,
        attack=0.040,
        release=0.92,
    ),
    "vowel": SoundProfile(
        name="vowel",
        duration=0.150,
        tone_hz=295.0,
        noise_mix=0.10,
        brightness=0.38,
        gain=0.72,
        attack=0.050,
        release=0.95,
    ),
    "muted": SoundProfile(
        name="muted",
        duration=0.120,
        tone_hz=235.0,
        noise_mix=0.12,
        brightness=0.24,
        gain=0.62,
        attack=0.035,
        release=0.88,
    ),
    "space": SoundProfile(
        name="space",
        duration=0.0,
        tone_hz=0.0,
        noise_mix=0.0,
        brightness=0.0,
        gain=0.0,
        attack=0.0,
        release=0.0,
    ),
    "punctuation": SoundProfile(
        name="punctuation",
        duration=0.150,
        tone_hz=360.0,
        noise_mix=0.18,
        brightness=0.48,
        gain=0.78,
        attack=0.030,
        release=0.90,
    ),
    "digit": SoundProfile(
        name="digit",
        duration=0.125,
        tone_hz=330.0,
        noise_mix=0.16,
        brightness=0.42,
        gain=0.72,
        attack=0.030,
        release=0.90,
    ),
    "unknown": SoundProfile(
        name="unknown",
        duration=0.110,
        tone_hz=250.0,
        noise_mix=0.12,
        brightness=0.26,
        gain=0.52,
        attack=0.040,
        release=0.86,
    ),
}


def validate_profiles(
    profiles: Mapping[str, SoundProfile],
) -> dict[str, SoundProfile]:
    """Return a copied profile map after validating its keys."""
    if not profiles:
        raise ValueError("At least one sound profile is required.")
    for name, profile in profiles.items():
        if name != profile.name:
            raise ValueError(
                f"Profile key {name!r} does not match profile name {profile.name!r}."
            )
    return dict(profiles)


__all__ = ["DEFAULT_PROFILES", "SoundProfile", "validate_profiles"]
