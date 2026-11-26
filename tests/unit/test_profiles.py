"""Unit tests for sound profile definitions."""

import pytest

from ticktone.profiles import DEFAULT_PROFILES, SoundProfile, validate_profiles


def test_default_profiles_include_required_categories() -> None:
    """Core character categories must have profiles."""
    expected = {"sharp", "soft", "vowel", "muted", "space", "punctuation"}
    assert expected.issubset(DEFAULT_PROFILES)
    for name in expected:
        assert isinstance(DEFAULT_PROFILES[name], SoundProfile)


def test_space_profile_is_silent() -> None:
    """Spaces represent pauses, not audible events."""
    profile = DEFAULT_PROFILES["space"]
    assert profile.gain == 0.0
    assert profile.duration == 0.0


def test_audible_profiles_have_weighted_body() -> None:
    """Audible profiles use developed low-mid taps, not thin high ticks."""
    names = {"sharp", "soft", "vowel", "muted", "punctuation", "digit", "unknown"}
    for name in names:
        profile = DEFAULT_PROFILES[name]
        assert profile.duration >= 0.10
        assert profile.tone_hz <= 400.0
        assert profile.noise_mix <= 0.25


def test_invalid_profile_values_are_rejected() -> None:
    """Out-of-range profile parameters fail explicitly."""
    with pytest.raises(ValueError, match="noise_mix"):
        SoundProfile(
            name="bad",
            duration=1.0,
            tone_hz=0.0,
            noise_mix=1.2,
            brightness=0.5,
            gain=0.5,
            attack=0.1,
            release=0.5,
        )


def test_profile_key_must_match_name() -> None:
    """Profile registries must use consistent keys."""
    profile = DEFAULT_PROFILES["sharp"]
    with pytest.raises(ValueError, match="does not match"):
        validate_profiles({"wrong": profile})
