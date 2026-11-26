"""Integration tests for text generation and WAV export."""

import hashlib
import math
import wave
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from ticktone import (
    DEFAULT_MAPPING,
    DEFAULT_PROFILES,
    AudioConfig,
    CharacterGroup,
    CharacterMapper,
    MappingProfile,
    Ticktone,
    TimingConfig,
)
from ticktone.modes import Natural
from ticktone.themes import Cozy, RetroHorror, SciFi

_FINGERPRINT_CONFIG = AudioConfig(
    sample_rate=44_100, amplitude=0.42, peak_limit=0.90, seed=0
)


def _pcm_hash(samples: np.ndarray) -> str:
    """Return the established 16-bit PCM fingerprint for a buffer."""
    pcm = np.rint(np.clip(samples, -1.0, 1.0) * 32_767.0).astype("<i2").tobytes()
    return hashlib.sha256(pcm).hexdigest()


def test_generate_and_export_text(tmp_path: Path) -> None:
    """The public API generates audio and writes a valid WAV file."""
    engine = Ticktone()
    audio = engine.generate("Hello World")

    assert audio.sample_rate == 44_100
    assert audio.samples.ndim == 1
    assert 0.0 < audio.peak <= 0.90
    assert 1.5 <= audio.duration_seconds <= 2.2

    path = engine.export(audio, tmp_path / "hello.wav")
    assert path.exists()

    with wave.open(str(path), "rb") as wav:
        assert wav.getnchannels() == 1
        assert wav.getsampwidth() == 2
        assert wav.getframerate() == audio.sample_rate
        assert wav.getnframes() == audio.samples.size


def test_same_input_and_config_is_deterministic() -> None:
    """Identical calls on an engine produce identical buffers."""
    engine = Ticktone()
    first = engine.generate("Tick, tack.")
    second = engine.generate("Tick, tack.")
    assert np.array_equal(first.samples, second.samples)


def test_configuration_is_applied() -> None:
    """Audio and timing configuration affect the generated buffer."""
    engine = Ticktone(
        audio=AudioConfig(sample_rate=48_000, amplitude=0.30),
        timing=TimingConfig(speed=2.0),
    )
    audio = engine.generate("abc")

    assert audio.sample_rate == 48_000
    assert audio.peak <= 0.30 + 1e-6


def test_default_output_has_weighted_low_mid_spectrum() -> None:
    """The default sound identity avoids both thin clicks and muddy rumble."""
    audio = Ticktone().generate("Hello World")
    samples = np.asarray(audio.samples, dtype=np.float64)
    spectrum = np.abs(np.fft.rfft(samples * np.hanning(samples.size)))
    frequencies = np.fft.rfftfreq(samples.size, 1 / audio.sample_rate)
    energy = spectrum**2
    centroid = float(np.sum(frequencies * energy) / np.sum(energy))

    assert 250.0 <= centroid <= 600.0


def test_default_hello_world_pcm_fingerprint_is_unchanged() -> None:
    """Themes and explicit default speed must not alter the established output."""
    engine = Ticktone()
    audio = engine.generate("Hello World")
    explicit_default = engine.generate("Hello World", speed=1.0)
    assert np.array_equal(audio.samples, explicit_default.samples)

    pcm = np.rint(np.clip(audio.samples, -1.0, 1.0) * 32_767.0).astype("<i2").tobytes()
    assert hashlib.sha256(pcm).hexdigest() == (
        "320aa93f38d3be1062b900cb154480fff5646433e3346fa94901b2af6592aa38"
    )


@pytest.mark.parametrize(
    ("factory", "expected"),
    [
        pytest.param(
            lambda: Ticktone(audio=_FINGERPRINT_CONFIG),
            "320aa93f38d3be1062b900cb154480fff5646433e3346fa94901b2af6592aa38",
            id="generic_default",
        ),
        pytest.param(
            lambda: Ticktone(mode=Natural(), audio=_FINGERPRINT_CONFIG),
            "320aa93f38d3be1062b900cb154480fff5646433e3346fa94901b2af6592aa38",
            id="natural_generic",
        ),
        pytest.param(
            lambda: Ticktone(
                mode=Natural("mechanical_keyboard"), audio=_FINGERPRINT_CONFIG
            ),
            "04dbadf472c255dab4c41824ddddc3a57b75adada0658b70bbf0d7d8064465f2",
            id="natural_mechanical",
        ),
        pytest.param(
            lambda: Ticktone(theme=Cozy(), audio=_FINGERPRINT_CONFIG),
            "c818631ac95722e0531b03882d753f249b8446755eb99866df9413c224ae8562",
            id="cozy",
        ),
        pytest.param(
            lambda: Ticktone(theme=SciFi(), audio=_FINGERPRINT_CONFIG),
            "9709786a44e23ef562d34c10d15379e2e5b09ed7ca2ed628d9f8c5490c18e09a",
            id="scifi",
        ),
        pytest.param(
            lambda: Ticktone(theme=RetroHorror(), audio=_FINGERPRINT_CONFIG),
            "3a50a04280d0fc14e2904508eef1721a8f87a2661470095e5c21718483e37650",
            id="retro_horror",
        ),
    ],
)
def test_identity_hello_world_fingerprints_unchanged(
    factory: Callable[[], Ticktone], expected: str
) -> None:
    """All default identities keep their established PCM fingerprints."""
    audio = factory().generate("Hello World")
    assert _pcm_hash(audio.samples) == expected


def test_custom_mapping_and_profiles_are_used_by_engine() -> None:
    """Custom groups and overrides can select custom sound profiles."""
    accent = replace(DEFAULT_PROFILES["sharp"], name="accent", tone_hz=410.0)
    profiles = {**DEFAULT_PROFILES, "accent": accent}
    mapping = MappingProfile(
        name="accented",
        groups=(CharacterGroup("accent", frozenset("qz")),) + DEFAULT_MAPPING.groups,
        overrides={"!": "accent"},
    )
    mapper = CharacterMapper(profile=mapping, valid_profiles=profiles)
    custom = Ticktone(mapper=mapper, profiles=profiles).generate("q!")
    default = Ticktone().generate("q!")

    assert not np.array_equal(custom.samples, default.samples)


def test_engine_rejects_mapping_references_missing_from_final_profiles() -> None:
    """Mapper validation is repeated against the engine's merged profiles."""
    accent = replace(DEFAULT_PROFILES["sharp"], name="accent")
    profiles = {**DEFAULT_PROFILES, "accent": accent}
    mapper = CharacterMapper({"a": "accent"}, valid_profiles=profiles)

    with pytest.raises(ValueError, match="Unknown profile for override"):
        Ticktone(mapper=mapper)


def test_engine_uses_custom_mapping_boundary_names() -> None:
    """Custom space and punctuation names are honored during timing."""
    pause = replace(DEFAULT_PROFILES["space"], name="pause")
    break_profile = replace(DEFAULT_PROFILES["punctuation"], name="break")
    profiles = {**DEFAULT_PROFILES, "pause": pause, "break": break_profile}
    mapping = MappingProfile(
        name="custom-boundaries",
        groups=DEFAULT_MAPPING.groups,
        overrides={},
        space_profile="pause",
        punctuation_profile="break",
    )
    mapper = CharacterMapper(profile=mapping, valid_profiles=profiles)

    custom = Ticktone(mapper=mapper, profiles=profiles).generate("a b!")
    default = Ticktone().generate("a b!")

    assert custom.duration_seconds == pytest.approx(default.duration_seconds)


def test_theme_selection_changes_output_and_exports(tmp_path: Path) -> None:
    """Selecting a theme changes the sound through the public API."""
    default = Ticktone().generate("Hello World")
    engine = Ticktone(theme=RetroHorror(intensity="intense"))
    horror = engine.generate("Hello World")

    assert not np.array_equal(default.samples, horror.samples)
    assert horror.duration_seconds > default.duration_seconds
    assert 0.0 < horror.peak <= 0.90

    path = engine.export(horror, tmp_path / "horror.wav")
    with wave.open(str(path), "rb") as wav:
        assert wav.getframerate() == horror.sample_rate
        assert wav.getnframes() == horror.samples.size


def test_theme_is_deterministic_and_intensities_differ() -> None:
    """Theme output is repeatable, while intensity remains meaningful."""
    text = "Horror, tick."
    first = Ticktone(theme=RetroHorror("moderate")).generate(text)
    second = Ticktone(theme=RetroHorror("moderate")).generate(text)
    subtle = Ticktone(theme=RetroHorror("subtle")).generate(text)
    intense = Ticktone(theme=RetroHorror("intense")).generate(text)

    assert np.array_equal(first.samples, second.samples)
    assert not np.array_equal(subtle.samples, intense.samples)
    assert intense.duration_seconds > subtle.duration_seconds


def test_theme_preserves_configuration_overrides() -> None:
    """Explicit audio and timing configuration still applies with a theme."""
    engine = Ticktone(
        theme=RetroHorror("subtle"),
        timing=TimingConfig(speed=2.0),
        audio=AudioConfig(sample_rate=48_000, amplitude=0.30),
    )
    audio = engine.generate("abc")

    assert audio.sample_rate == 48_000
    assert audio.peak <= 0.30 + 1e-6


@pytest.mark.parametrize("use_theme", [False, True])
def test_generation_speed_changes_duration_with_default_and_theme(
    use_theme: bool,
) -> None:
    """Per-call pacing works for the default sound and themed configurations."""
    engine = Ticktone(theme=RetroHorror("moderate") if use_theme else None)
    slow = engine.generate("Hello World", speed=0.5)
    normal = engine.generate("Hello World", speed=1.0)
    fast = engine.generate("Hello World", speed=2.0)

    assert slow.duration_seconds > normal.duration_seconds > fast.duration_seconds


@pytest.mark.parametrize("speed", [0.5, 0.75, 1.0, 1.25, 1.5, 2.0])
def test_generation_speed_is_deterministic(speed: float) -> None:
    """Every supported pacing value produces repeatable output."""
    engine = Ticktone(theme=RetroHorror("subtle"))
    first = engine.generate("Tick, tack.", speed=speed)
    second = engine.generate("Tick, tack.", speed=speed)

    assert np.array_equal(first.samples, second.samples)


def test_generation_speed_preserves_single_event_timbre() -> None:
    """Pacing changes spacing, not pitch or the individual event waveform."""
    engine = Ticktone()
    sample_rate = 44_100
    duration = DEFAULT_PROFILES["vowel"].duration
    segments: dict[float, np.ndarray] = {}

    for speed in (0.5, 1.0, 2.0):
        audio = engine.generate("a", speed=speed)
        start = int(round((0.015 / speed) * sample_rate))
        length = int(round(duration * sample_rate))
        segments[speed] = audio.samples[start : start + length]

    assert np.array_equal(segments[0.5], segments[1.0])
    assert np.array_equal(segments[2.0], segments[1.0])


@pytest.mark.parametrize("speed", [0.0, 2.01, math.inf, math.nan, "fast"])
def test_generate_rejects_invalid_speed(speed: object) -> None:
    """The public API rejects missing or invalid pacing values clearly."""
    with pytest.raises(ValueError, match="speed must be a finite number"):
        Ticktone().generate("abc", speed=speed)


def test_maximum_speed_with_overlaps_is_safe() -> None:
    """Fast overlapping events stay finite and below the clipping threshold."""
    audio = Ticktone(theme=RetroHorror("intense")).generate("TTTTTTTTTT", speed=2.0)
    samples = np.asarray(audio.samples)

    assert np.all(np.isfinite(samples))
    assert 0.0 < audio.peak <= 0.90
    assert int(np.count_nonzero(np.abs(samples) >= 1.0)) == 0
