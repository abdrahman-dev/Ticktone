"""Unit tests for event timing."""

import math
from dataclasses import replace

import pytest

from ticktone.core.timing import TimingConfig, apply_timing
from ticktone.mapping import CharacterMapper, SoundEvent
from ticktone.profiles import DEFAULT_PROFILES


def test_events_are_ordered_and_non_overlapping() -> None:
    """Timed events advance monotonically without overlap."""
    events = CharacterMapper().map("ab cd")
    timed, total_duration = apply_timing(events, DEFAULT_PROFILES, TimingConfig())

    assert len(timed) == len(events)
    for previous, current in zip(timed, timed[1:], strict=False):
        assert current.start >= previous.start + previous.duration
    assert total_duration >= timed[-1].start + timed[-1].duration


def test_space_creates_a_silent_pause() -> None:
    """Space events consume time but do not add sound."""
    events = CharacterMapper().map("a b")
    timed, _ = apply_timing(events, DEFAULT_PROFILES, TimingConfig())
    space = timed[1]

    assert space.event.profile == "space"
    assert space.duration == pytest.approx(0.180)
    assert timed[2].gap_before == 0.0


def test_punctuation_uses_longer_gap() -> None:
    """Punctuation separates neighboring events more than letters."""
    events = CharacterMapper().map("a,b")
    timed, _ = apply_timing(events, DEFAULT_PROFILES, TimingConfig())
    for punctuated in (timed[1], timed[2]):
        assert 0.9 * 0.280 <= punctuated.gap_before <= 1.1 * 0.280
        assert punctuated.gap_before > 0.038


def test_custom_boundary_profile_names_match_default_behavior() -> None:
    """Boundary profile names are configurable without changing timing."""
    pause = replace(DEFAULT_PROFILES["space"], name="pause")
    break_profile = replace(DEFAULT_PROFILES["punctuation"], name="break")
    profiles = {**DEFAULT_PROFILES, "pause": pause, "break": break_profile}
    custom_events = [
        SoundEvent(0, "a", "vowel"),
        SoundEvent(1, " ", "pause"),
        SoundEvent(2, "b", "vowel"),
        SoundEvent(3, "!", "break"),
    ]
    default_events = [
        SoundEvent(0, "a", "vowel"),
        SoundEvent(1, " ", "space"),
        SoundEvent(2, "b", "vowel"),
        SoundEvent(3, "!", "punctuation"),
    ]

    custom, custom_total = apply_timing(
        custom_events,
        profiles,
        TimingConfig(),
        space_profile="pause",
        punctuation_profile="break",
    )
    default, default_total = apply_timing(
        default_events, DEFAULT_PROFILES, TimingConfig()
    )

    assert [event.start for event in custom] == pytest.approx(
        [event.start for event in default]
    )
    assert [event.gap_before for event in custom] == pytest.approx(
        [event.gap_before for event in default]
    )
    assert [event.duration for event in custom] == pytest.approx(
        [event.duration for event in default]
    )
    assert custom_total == pytest.approx(default_total)


def test_character_gaps_are_not_uniform() -> None:
    """Deterministic micro-variation keeps the rhythm from feeling mechanical."""
    events = CharacterMapper().map("abcdef")
    timed, _ = apply_timing(events, DEFAULT_PROFILES, TimingConfig())
    gaps = [round(event.gap_before, 6) for event in timed[1:]]
    assert len(set(gaps)) > 1


def test_speed_scales_the_whole_timeline() -> None:
    """Doubling speed halves the generated duration."""
    events = CharacterMapper().map("abc")
    _, slow = apply_timing(events, DEFAULT_PROFILES, TimingConfig(speed=1.0))
    _, fast = apply_timing(events, DEFAULT_PROFILES, TimingConfig(speed=2.0))
    assert fast == pytest.approx(slow / 2.0)


def test_invalid_timing_config_is_rejected() -> None:
    """Non-positive speed fails explicitly."""
    with pytest.raises(ValueError, match="speed"):
        TimingConfig(speed=0.0)


@pytest.mark.parametrize("speed", [0.5, 0.75, 1.0, 1.25, 1.5, 2.0])
def test_supported_generation_speeds_are_accepted(speed: float) -> None:
    """Every documented pacing value is valid."""
    events = CharacterMapper().map("abc")
    timed, total_duration = apply_timing(
        events, DEFAULT_PROFILES, TimingConfig(), speed=speed
    )

    assert len(timed) == len(events)
    assert total_duration > timed[-1].start + timed[-1].duration


def test_generation_speed_scales_gaps_but_not_event_durations() -> None:
    """Per-call pacing changes cadence while preserving each event envelope."""
    events = CharacterMapper().map("ab cd")
    normal, normal_total = apply_timing(
        events, DEFAULT_PROFILES, TimingConfig(), speed=1.0
    )
    fast, fast_total = apply_timing(events, DEFAULT_PROFILES, TimingConfig(), speed=2.0)

    audible_normal = [
        event.duration for event in normal if event.event.profile != "space"
    ]
    audible_fast = [event.duration for event in fast if event.event.profile != "space"]
    assert audible_fast == pytest.approx(audible_normal)
    assert fast[1].gap_before == pytest.approx(normal[1].gap_before / 2.0)
    assert fast[2].duration == pytest.approx(normal[2].duration / 2.0)
    assert fast_total < normal_total


def test_generation_speed_scales_boundary_silence() -> None:
    """Leading and trailing silence follow the requested pacing."""
    events = CharacterMapper().map("a")
    slow, slow_total = apply_timing(events, DEFAULT_PROFILES, TimingConfig(), speed=0.5)
    normal, normal_total = apply_timing(
        events, DEFAULT_PROFILES, TimingConfig(), speed=1.0
    )

    assert slow[0].start == pytest.approx(0.030)
    assert normal[0].start == pytest.approx(0.015)
    assert slow_total - slow[0].duration > normal_total - normal[0].duration


def test_fast_generation_still_contains_every_event() -> None:
    """Overlapping events are not truncated at maximum speed."""
    events = CharacterMapper().map("abcdef")
    timed, total_duration = apply_timing(
        events, DEFAULT_PROFILES, TimingConfig(), speed=2.0
    )

    assert total_duration >= timed[-1].start + timed[-1].duration


@pytest.mark.parametrize(
    "speed", [0.0, 0.49, 2.01, -1.0, math.nan, math.inf, True, "1.0"]
)
def test_invalid_generation_speed_is_rejected(speed: object) -> None:
    """Out-of-range or non-numeric pacing fails explicitly."""
    events = CharacterMapper().map("abc")
    with pytest.raises(ValueError, match="speed must be a finite number"):
        apply_timing(events, DEFAULT_PROFILES, TimingConfig(), speed=speed)
