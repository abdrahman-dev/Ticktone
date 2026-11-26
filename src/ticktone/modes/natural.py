"""Natural mode: stylized, customizable device-like typing sounds."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import replace
from numbers import Real

from ticktone.core.timing import RhythmConfig, TimingConfig
from ticktone.profiles import DEFAULT_PROFILES, SoundProfile
from ticktone.themes.base import ThemeConfig, ThemeEffects

CONTROL_NAMES = (
    "pitch",
    "impact",
    "depth",
    "brightness",
    "resonance",
    "decay",
    "noise",
    "variation",
    "spacing",
    "randomness",
)

_NEUTRAL_CONTROLS: dict[str, float] = {name: 0.5 for name in CONTROL_NAMES}

_DEVICE_CONTROLS: dict[str, dict[str, float]] = {
    "generic": dict(_NEUTRAL_CONTROLS),
    "custom": dict(_NEUTRAL_CONTROLS),
    "mechanical_keyboard": {
        "pitch": 0.55,
        "impact": 0.72,
        "depth": 0.68,
        "brightness": 0.42,
        "resonance": 0.55,
        "decay": 0.46,
        "noise": 0.42,
        "variation": 0.45,
        "spacing": 0.38,
        "randomness": 0.32,
    },
    "membrane_keyboard": {
        "pitch": 0.42,
        "impact": 0.32,
        "depth": 0.34,
        "brightness": 0.24,
        "resonance": 0.28,
        "decay": 0.32,
        "noise": 0.24,
        "variation": 0.34,
        "spacing": 0.46,
        "randomness": 0.24,
    },
    "typewriter": {
        "pitch": 0.48,
        "impact": 0.86,
        "depth": 0.78,
        "brightness": 0.52,
        "resonance": 0.68,
        "decay": 0.70,
        "noise": 0.62,
        "variation": 0.64,
        "spacing": 0.62,
        "randomness": 0.52,
    },
    "terminal": {
        "pitch": 0.66,
        "impact": 0.56,
        "depth": 0.30,
        "brightness": 0.66,
        "resonance": 0.36,
        "decay": 0.30,
        "noise": 0.40,
        "variation": 0.30,
        "spacing": 0.38,
        "randomness": 0.26,
    },
}


def _validate_control(name: str, value: float | None) -> float | None:
    """Validate one normalized control value."""
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(f"Natural control {name!r} must be between 0 and 1.")
    number = float(value)
    if not math.isfinite(number) or not 0.0 <= number <= 1.0:
        raise ValueError(f"Natural control {name!r} must be between 0 and 1.")
    return number


def _balanced(value: float, span: float) -> float:
    """Map a normalized control to a multiplier centered at 1.0."""
    return 1.0 + (value - 0.5) * span


def _build_profiles(controls: Mapping[str, float]) -> dict[str, SoundProfile]:
    """Build Natural profiles from the default character identities."""
    pitch_factor = _balanced(controls["pitch"], 0.8)
    brightness_factor = _balanced(controls["brightness"], 1.0)
    noise_factor = _balanced(controls["noise"], 1.0)

    profiles = {}
    for name, profile in DEFAULT_PROFILES.items():
        if profile.gain == 0.0:
            profiles[name] = profile
            continue
        profiles[name] = replace(
            profile,
            tone_hz=profile.tone_hz * pitch_factor,
            brightness=min(1.0, profile.brightness * brightness_factor),
            noise_mix=min(1.0, profile.noise_mix * noise_factor),
        )
    return profiles


def _build_timing(controls: Mapping[str, float]) -> TimingConfig:
    """Build spacing settings while preserving the default event durations."""
    spacing_factor = _balanced(controls["spacing"], 0.9)
    base = TimingConfig()
    return TimingConfig(
        speed=base.speed,
        leading_silence=base.leading_silence,
        trailing_silence=base.trailing_silence,
        character_gap=base.character_gap * spacing_factor,
        word_gap=base.word_gap * spacing_factor,
        punctuation_gap=base.punctuation_gap * spacing_factor,
    )


def _build_effects(controls: Mapping[str, float]) -> ThemeEffects:
    """Map sound controls onto existing synthesis-layer effects."""
    variation = max(0.0, (controls["variation"] - 0.5) * 0.4)
    randomness = max(0.0, (controls["randomness"] - 0.5) * 0.4)
    return ThemeEffects(
        body_gain=_balanced(controls["depth"], 0.9),
        impact_gain=_balanced(controls["impact"], 0.8),
        detail_gain=_balanced(controls["brightness"], 1.0),
        resonance_gain=_balanced(controls["resonance"], 1.0),
        decay_scale=_balanced(controls["decay"], 0.8),
        static_texture=max(0.0, (controls["noise"] - 0.5) * 0.24),
        variation=variation,
        randomness=randomness,
    )


class Natural:
    """Stylized device-like typing mode with normalized sound controls.

    ``generic`` is the neutral starting point and preserves the established
    default sound. Other devices are starting points, not strict simulations.
    Pacing remains a per-generation concern via ``generate(speed=...)``.
    """

    def __init__(
        self,
        device: str = "generic",
        *,
        pitch: float | None = None,
        impact: float | None = None,
        depth: float | None = None,
        brightness: float | None = None,
        resonance: float | None = None,
        decay: float | None = None,
        noise: float | None = None,
        variation: float | None = None,
        spacing: float | None = None,
        randomness: float | None = None,
    ) -> None:
        """Create a Natural configuration from a device preset and overrides."""
        normalized = device.casefold()
        if normalized not in _DEVICE_CONTROLS:
            options = ", ".join(_DEVICE_CONTROLS)
            raise ValueError(f"Unknown Natural device: {device!r}. Use {options}.")

        overrides = {
            "pitch": pitch,
            "impact": impact,
            "depth": depth,
            "brightness": brightness,
            "resonance": resonance,
            "decay": decay,
            "noise": noise,
            "variation": variation,
            "spacing": spacing,
            "randomness": randomness,
        }
        controls = dict(_DEVICE_CONTROLS[normalized])
        for name, value in overrides.items():
            checked = _validate_control(name, value)
            if checked is not None:
                controls[name] = checked

        self._device = normalized
        self._controls = controls
        self._config = self._build_config()

    @property
    def name(self) -> str:
        """Return the stable mode identifier."""
        return self._config.name

    @property
    def device(self) -> str:
        """Return the selected device preset name."""
        return self._device

    @property
    def controls(self) -> Mapping[str, float]:
        """Return a copy of the resolved normalized controls."""
        return dict(self._controls)

    def config(self) -> ThemeConfig:
        """Return the complete Natural configuration."""
        return self._config

    def _build_config(self) -> ThemeConfig:
        """Build the shared configuration contract for this mode."""
        controls = self._controls
        rhythm_amount = 0.08 * _balanced(controls["variation"], 2.0)
        renderer = "legacy" if self._device == "generic" else self._device
        return ThemeConfig(
            name="natural",
            profiles=_build_profiles(controls),
            timing=_build_timing(controls),
            rhythm=RhythmConfig(amount=rhythm_amount, stride=3, period=5),
            effects=_build_effects(controls),
            renderer=renderer,
        )

    def __repr__(self) -> str:
        """Return a concise developer-friendly representation."""
        return f"Natural(device={self._device!r})"


__all__ = ["CONTROL_NAMES", "Natural"]
