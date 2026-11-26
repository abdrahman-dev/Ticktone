"""Configurable timing and sequencing for sound events."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from numbers import Real

from ticktone.mapping import SoundEvent
from ticktone.profiles import SoundProfile

_MIN_GENERATION_SPEED = 0.5
_MAX_GENERATION_SPEED = 2.0
_SPEED_ERROR = (
    "speed must be a finite number between "
    f"{_MIN_GENERATION_SPEED} and {_MAX_GENERATION_SPEED}."
)


@dataclass(frozen=True, slots=True)
class TimingConfig:
    """Spacing and duration controls for generated audio.

    Higher ``speed`` values shorten event durations and gaps proportionally.
    Defaults favor slower, deliberate taps with clear word boundaries. Per-call
    pacing is controlled separately by ``generate(speed=...)`` so individual
    event envelopes are not compressed.
    """

    speed: float = 1.0
    leading_silence: float = 0.015
    trailing_silence: float = 0.080
    character_gap: float = 0.038
    word_gap: float = 0.180
    punctuation_gap: float = 0.280

    def __post_init__(self) -> None:
        """Validate timing values explicitly."""
        if not math.isfinite(self.speed) or self.speed <= 0:
            raise ValueError("Timing speed must be a finite positive number.")
        for field_name in (
            "leading_silence",
            "trailing_silence",
            "character_gap",
            "word_gap",
            "punctuation_gap",
        ):
            value = getattr(self, field_name)
            if not math.isfinite(value) or value < 0:
                raise ValueError(
                    f"Timing {field_name} must be finite and non-negative."
                )


@dataclass(frozen=True, slots=True)
class RhythmConfig:
    """Deterministic gap variation used by sound themes."""

    amount: float = 0.08
    stride: int = 3
    period: int = 5

    def __post_init__(self) -> None:
        """Validate rhythm values explicitly."""
        if not 0.0 <= self.amount <= 0.5:
            raise ValueError("Rhythm amount must be between 0 and 0.5.")
        if self.stride < 1:
            raise ValueError("Rhythm stride must be at least 1.")
        if self.period < 2:
            raise ValueError("Rhythm period must be at least 2.")


@dataclass(frozen=True, slots=True)
class TimedEvent:
    """A sound event placed on a timeline."""

    event: SoundEvent
    start: float
    duration: float
    gap_before: float


def _validate_generation_speed(speed: float) -> float:
    """Validate per-generation pacing and return it as a float."""
    if isinstance(speed, bool) or not isinstance(speed, Real):
        raise ValueError(_SPEED_ERROR)
    value = float(speed)
    if not math.isfinite(value) or not (
        _MIN_GENERATION_SPEED <= value <= _MAX_GENERATION_SPEED
    ):
        raise ValueError(_SPEED_ERROR)
    return value


def _gap_variation(index: int) -> float:
    """Return the legacy rhythm variation for the default sound."""
    return 1.0 + 0.08 * (((index * 3) % 5) - 2) / 2.0


def _variation_from_rhythm(index: int, rhythm: RhythmConfig) -> float:
    """Return deterministic rhythm variation from a theme configuration."""
    spread = (rhythm.period - 1) / 2.0
    offset = ((index * rhythm.stride) % rhythm.period) - spread
    return 1.0 + rhythm.amount * offset / spread


def apply_timing(
    events: Sequence[SoundEvent],
    profiles: Mapping[str, SoundProfile],
    config: TimingConfig,
    rhythm: RhythmConfig | None = None,
    *,
    speed: float = 1.0,
    space_profile: str = "space",
    punctuation_profile: str = "punctuation",
) -> tuple[list[TimedEvent], float]:
    """Place events on a timeline and return the total audio duration.

    ``speed`` scales gaps and boundary silence only. Individual event durations
    are preserved so pitch and synthesis envelopes are unaffected. Boundary
    profile names are configurable while defaulting to the established names.
    """
    generation_speed = _validate_generation_speed(speed)
    gap_divisor = config.speed * generation_speed
    cursor = config.leading_silence / gap_divisor
    timed: list[TimedEvent] = []
    previous_profile: str | None = None

    for event in events:
        if event.profile not in profiles:
            raise ValueError(f"Unknown sound profile: {event.profile!r}")

        if rhythm is None:
            variation = _gap_variation(event.index)
        else:
            variation = _variation_from_rhythm(event.index, rhythm)

        if previous_profile is None:
            gap = 0.0
        elif event.profile == space_profile or previous_profile == space_profile:
            gap = 0.0
        elif (
            event.profile == punctuation_profile
            or previous_profile == punctuation_profile
        ):
            gap = config.punctuation_gap * variation / gap_divisor
        else:
            gap = config.character_gap * variation / gap_divisor

        if event.profile == space_profile:
            duration = config.word_gap / gap_divisor
        else:
            duration = profiles[event.profile].duration / config.speed

        start = cursor + gap
        timed.append(
            TimedEvent(event=event, start=start, duration=duration, gap_before=gap)
        )
        cursor = start + duration
        previous_profile = event.profile

    total_duration = cursor + config.trailing_silence / gap_divisor
    return timed, total_duration


__all__ = [
    "RhythmConfig",
    "TimedEvent",
    "TimingConfig",
    "apply_timing",
]
