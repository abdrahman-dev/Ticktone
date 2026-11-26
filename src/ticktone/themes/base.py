"""Base contracts for reusable Ticktone sound themes."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from ticktone.core.timing import RhythmConfig, TimingConfig
from ticktone.profiles import SoundProfile


@dataclass(frozen=True, slots=True)
class ThemeEffects:
    """Synthesis-layer modifiers supplied by a theme or sound mode."""

    drive: float = 0.0
    detune: float = 0.0
    wobble: float = 0.0
    body_gain: float = 1.0
    resonance_gain: float = 1.0
    impact_gain: float = 1.0
    detail_gain: float = 1.0
    static_texture: float = 0.0
    space_mix: float = 0.0
    decay_scale: float = 1.0
    attack_scale: float = 1.0
    variation: float = 0.0
    randomness: float = 0.0

    def __post_init__(self) -> None:
        """Validate theme effect values explicitly."""
        bounded = {
            "drive": (0.0, 1.0),
            "detune": (0.0, 0.1),
            "wobble": (0.0, 2.0),
            "static_texture": (0.0, 1.0),
            "space_mix": (0.0, 1.0),
            "variation": (0.0, 1.0),
            "randomness": (0.0, 1.0),
        }
        for name, (low, high) in bounded.items():
            value = getattr(self, name)
            if not math.isfinite(value) or not low <= value <= high:
                raise ValueError(f"Theme effect {name} is outside [{low}, {high}].")

        for name in ("body_gain", "resonance_gain", "impact_gain", "detail_gain"):
            value = getattr(self, name)
            if not math.isfinite(value) or value < 0.0:
                raise ValueError(f"Theme effect {name} must be non-negative.")

        for name in ("decay_scale", "attack_scale"):
            value = getattr(self, name)
            if not math.isfinite(value) or value <= 0.0:
                raise ValueError(f"Theme effect {name} must be positive.")


@dataclass(frozen=True, slots=True)
class ThemeConfig:
    """Complete configuration supplied by a sound theme or sound mode."""

    name: str
    profiles: Mapping[str, SoundProfile]
    timing: TimingConfig
    rhythm: RhythmConfig
    effects: ThemeEffects
    renderer: str = "legacy"

    def __post_init__(self) -> None:
        """Validate theme configuration explicitly."""
        if not self.name:
            raise ValueError("Theme name must not be empty.")
        if not self.profiles:
            raise ValueError("Theme must provide at least one profile.")
        if not self.renderer:
            raise ValueError("Renderer name must not be empty.")


@runtime_checkable
class SoundTheme(Protocol):
    """Structural contract for future sound themes."""

    @property
    def name(self) -> str:
        """Return the stable theme identifier."""
        ...

    def config(self) -> ThemeConfig:
        """Return the theme's immutable configuration."""
        ...


__all__ = ["SoundTheme", "ThemeConfig", "ThemeEffects"]
