"""Unit tests for procedural synthesis."""

import numpy as np
import pytest

from ticktone.audio import AudioBuffer, AudioConfig, synthesize
from ticktone.audio import synthesizer as synthesizer_module
from ticktone.core.timing import TimingConfig, apply_timing
from ticktone.mapping import CharacterMapper
from ticktone.profiles import DEFAULT_PROFILES


def _audio_for(text: str, config: AudioConfig | None = None) -> AudioBuffer:
    events = CharacterMapper().map(text)
    timed, total_duration = apply_timing(events, DEFAULT_PROFILES, TimingConfig())
    return synthesize(timed, DEFAULT_PROFILES, config or AudioConfig(), total_duration)


def test_empty_text_produces_silence() -> None:
    """No events still yields a valid, silent buffer."""
    audio = _audio_for("")
    assert audio.samples.size > 0
    assert audio.peak == 0.0


def test_output_is_deterministic() -> None:
    """Identical inputs produce identical samples."""
    first = _audio_for("Hello")
    second = _audio_for("Hello")
    assert np.array_equal(first.samples, second.samples)


def test_peak_stays_within_configured_limit() -> None:
    """The safety ceiling prevents clipping."""
    audio = _audio_for("TTTTTT", AudioConfig(amplitude=1.0, peak_limit=0.5))
    assert audio.peak <= 0.5 + 1e-6


def test_waveform_boundaries_are_quiet() -> None:
    """Global fades avoid abrupt start/end discontinuities."""
    audio = _audio_for("a")
    assert abs(float(audio.samples[0])) < 1e-6
    assert abs(float(audio.samples[-1])) < 1e-6


def test_profiles_produce_distinct_audio() -> None:
    """Sharp and vowel profiles generate different waveforms."""
    sharp = _audio_for("t")
    vowel = _audio_for("a")
    assert not np.array_equal(sharp.samples, vowel.samples)


def test_unknown_renderer_is_rejected() -> None:
    """Renderer names are validated explicitly."""
    events = CharacterMapper().map("abc")
    timed, duration = apply_timing(events, DEFAULT_PROFILES, TimingConfig())
    with pytest.raises(ValueError, match="Unknown renderer"):
        synthesize(timed, DEFAULT_PROFILES, AudioConfig(), duration, renderer="nope")


def test_renderer_without_event_context_is_unchanged() -> None:
    """The optional event argument does not alter a direct renderer call."""
    from ticktone.audio.cozy_renderer import render_event

    profile = DEFAULT_PROFILES["vowel"]
    without_context = render_event(
        profile, 128, 44_100, np.random.default_rng(7), None, 0
    )
    with_context = render_event(
        profile,
        128,
        44_100,
        np.random.default_rng(7),
        None,
        0,
        event=CharacterMapper().map("a")[0],
    )

    assert np.array_equal(without_context, with_context)


@pytest.mark.parametrize(
    ("renderer_name", "attribute"),
    [
        ("legacy", "_render_profile"),
        ("mechanical_keyboard", "render_natural_event"),
        ("cozy", "render_cozy_event"),
        ("scifi", "render_scifi_event"),
        ("retro_horror", "render_horror_event"),
    ],
)
def test_renderers_receive_full_sound_event(
    monkeypatch: pytest.MonkeyPatch,
    renderer_name: str,
    attribute: str,
) -> None:
    """Renderer dispatch passes the immutable event context through."""
    captured: list[object] = []
    original = getattr(synthesizer_module, attribute)

    def spy(*args: object, **kwargs: object) -> np.ndarray:
        captured.append(kwargs.get("event"))
        return original(*args, **kwargs)

    monkeypatch.setattr(synthesizer_module, attribute, spy)

    events = CharacterMapper().map("a")
    timed, duration = apply_timing(events, DEFAULT_PROFILES, TimingConfig())
    synthesize(
        timed,
        DEFAULT_PROFILES,
        AudioConfig(),
        duration,
        renderer=renderer_name,
    )

    assert captured == [events[0]]
