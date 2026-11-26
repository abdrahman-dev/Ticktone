"""Dedicated precise, atmospheric renderer for the Sci-Fi theme."""

from __future__ import annotations

import math
from collections.abc import Mapping

import numpy as np
from scipy import signal

from ticktone.mapping import SoundEvent
from ticktone.profiles import SoundProfile
from ticktone.themes.base import ThemeEffects

_TWO_PI = 2.0 * math.pi
_GOLDEN_RATIO = 0.6180339887498949
RENDERER = "scifi"

_NEUTRAL_CONTROLS: dict[str, float] = {
    "body": 0.95,
    "impact": 0.60,
    "detail": 0.85,
    "resonance": 0.80,
    "texture": 0.06,
    "space": 0.12,
    "decay": 0.95,
    "variation": 0.08,
    "randomness": 0.04,
}

_PATTERNS: dict[str, tuple[tuple[float, float], ...]] = {
    "sharp": ((0.0, 1.0), (0.014, 0.42)),
    "soft": ((0.0, 0.85),),
    "vowel": ((0.0, 1.0), (0.024, 0.34)),
    "muted": ((0.0, 0.80),),
    "punctuation": ((0.0, 1.0), (0.018, 0.48), (0.038, 0.26)),
    "digit": ((0.0, 1.0), (0.012, 0.36)),
    "unknown": ((0.0, 0.86),),
}


def _controls(effects: ThemeEffects | None) -> dict[str, float]:
    """Return Sci-Fi controls with neutral fallbacks for direct rendering."""
    if effects is None:
        return dict(_NEUTRAL_CONTROLS)
    return {
        "body": effects.body_gain,
        "impact": effects.impact_gain,
        "detail": effects.detail_gain,
        "resonance": effects.resonance_gain,
        "texture": effects.static_texture,
        "space": effects.space_mix,
        "decay": effects.decay_scale,
        "variation": effects.variation,
        "randomness": effects.randomness,
    }


def _band_noise(
    rng: np.random.Generator,
    length: int,
    low_hz: float,
    high_hz: float,
    sample_rate: int,
) -> np.ndarray:
    """Return unit-RMS band-passed noise for short digital transients."""
    data = rng.standard_normal(length)
    data -= data.mean()
    nyquist = sample_rate * 0.5
    low = float(np.clip(low_hz, 40.0, nyquist * 0.80))
    high = float(np.clip(high_hz, low + 40.0, nyquist * 0.92))
    sos = signal.butter(2, [low, high], btype="band", output="sos", fs=sample_rate)
    filtered = signal.sosfilt(sos, data)
    rms = float(np.sqrt(np.mean(filtered**2)))
    if rms > 0.0:
        filtered /= rms
    return filtered


def _lowpass(data: np.ndarray, cutoff: float, sample_rate: int) -> np.ndarray:
    """Apply the gentle low-pass used by the atmospheric echo chain."""
    nyquist = sample_rate * 0.5
    safe_cutoff = float(np.clip(cutoff, 120.0, nyquist * 0.92))
    sos = signal.butter(1, safe_cutoff, btype="low", output="sos", fs=sample_rate)
    return signal.sosfilt(sos, data)


def _finish(sample: np.ndarray, sample_rate: int) -> np.ndarray:
    """Remove DC offset and fade the event ending smoothly."""
    result = sample - sample.mean()
    fade = min(max(1, int(round(0.004 * sample_rate))), max(1, result.size // 4))
    if fade > 1:
        curve = 0.5 - 0.5 * np.cos(np.pi * np.arange(fade) / (fade - 1))
        result[-fade:] *= curve[::-1]
    return result


def _event_variation(
    controls: Mapping[str, float], index: int, rng: np.random.Generator
) -> tuple[float, float]:
    """Return restrained gain and tuning differences between repeated events."""
    phase = _TWO_PI * ((index * _GOLDEN_RATIO) % 1.0)
    gain = 1.0 + controls["variation"] * 0.10 * math.sin(phase)
    frequency = 1.0 + controls["variation"] * 0.018 * math.sin(phase + 0.8)

    if controls["randomness"] > 0.0:
        gain *= 1.0 + controls["randomness"] * 0.06 * rng.uniform(-1.0, 1.0)
        frequency *= 1.0 + controls["randomness"] * 0.010 * rng.uniform(-1.0, 1.0)

    return max(0.70, gain), max(0.94, frequency)


def _category_shape(profile_name: str) -> dict[str, float]:
    """Return synthetic shaping for one character category."""
    shapes: dict[str, dict[str, float]] = {
        "sharp": {
            "frequency": 1.12,
            "body": 0.80,
            "transient": 1.20,
            "modulation": 0.85,
            "resonance": 0.70,
            "texture": 0.70,
            "decay": 0.80,
        },
        "soft": {
            "frequency": 0.92,
            "body": 0.70,
            "transient": 0.70,
            "modulation": 0.60,
            "resonance": 1.05,
            "texture": 1.30,
            "decay": 1.05,
        },
        "vowel": {
            "frequency": 0.88,
            "body": 1.20,
            "transient": 0.55,
            "modulation": 0.55,
            "resonance": 1.15,
            "texture": 0.75,
            "decay": 1.15,
        },
        "muted": {
            "frequency": 0.82,
            "body": 0.95,
            "transient": 0.45,
            "modulation": 0.40,
            "resonance": 0.65,
            "texture": 0.65,
            "decay": 0.85,
        },
        "punctuation": {
            "frequency": 1.04,
            "body": 0.90,
            "transient": 1.05,
            "modulation": 0.95,
            "resonance": 1.00,
            "texture": 0.95,
            "decay": 0.95,
        },
        "digit": {
            "frequency": 1.00,
            "body": 0.95,
            "transient": 0.90,
            "modulation": 0.70,
            "resonance": 0.90,
            "texture": 0.85,
            "decay": 0.90,
        },
        "unknown": {
            "frequency": 0.88,
            "body": 0.75,
            "transient": 0.55,
            "modulation": 0.50,
            "resonance": 0.75,
            "texture": 0.80,
            "decay": 0.90,
        },
    }
    return shapes.get(profile_name, shapes["unknown"])


def render_event(
    profile: SoundProfile,
    length: int,
    sample_rate: int,
    rng: np.random.Generator,
    effects: ThemeEffects | None,
    index: int,
    *,
    event: SoundEvent | None = None,
) -> np.ndarray:
    """Render a gated FM pulse sequence with a restrained electronic tail.

    ``event`` exposes context metadata and is intentionally unused for now.
    """
    controls = _controls(effects)
    shape = _category_shape(profile.name)
    pattern = _PATTERNS.get(profile.name, _PATTERNS["unknown"])
    time = np.arange(length, dtype=np.float64) / sample_rate
    gain_jitter, frequency_jitter = _event_variation(controls, index, rng)

    decay = controls["decay"] * shape["decay"]
    brightness = float(np.clip(profile.brightness * controls["detail"], 0.0, 1.0))
    frequency = max(80.0, profile.tone_hz) * shape["frequency"] * frequency_jitter
    modulation_hz = min(frequency * (1.9 + 0.2 * brightness), sample_rate * 0.40)
    resonance_hz = min(frequency * (1.85 + 0.35 * brightness), sample_rate * 0.42)
    modulation_depth = shape["modulation"] * (0.28 + 0.55 * brightness)
    sample = np.zeros(length, dtype=np.float64)

    for offset, weight in pattern:
        pulse_time = np.maximum(0.0, time - offset)
        active = pulse_time > 0.0
        envelope = (
            active
            * (1.0 - np.exp(-pulse_time / 0.0009))
            * np.exp(-pulse_time / (0.026 * decay))
        )

        glide_seconds = 0.006
        phase = _TWO_PI * (
            frequency * pulse_time
            + frequency
            * 0.06
            * glide_seconds
            * (1.0 - np.exp(-pulse_time / glide_seconds))
        )
        modulator = modulation_depth * np.sin(
            _TWO_PI * modulation_hz * pulse_time + 0.4 * index
        )
        modulator *= np.exp(-pulse_time / (0.010 * decay))
        core = np.sin(phase + modulator) + 0.26 * np.sin(2.03 * phase + 0.6)
        core *= envelope * weight
        sample += core * controls["body"] * shape["body"]

        ring_phase = _TWO_PI * resonance_hz * pulse_time + 0.18 * np.sin(
            _TWO_PI * frequency * 0.17 * pulse_time + index
        )
        ring = np.sin(ring_phase) * np.exp(-pulse_time / (0.020 * decay))
        ring *= active * controls["resonance"] * shape["resonance"] * 0.20
        sample += ring * weight

    transient_noise = _band_noise(
        rng,
        length,
        1_600.0 + brightness * 2_200.0,
        3_800.0 + brightness * 4_500.0,
        sample_rate,
    )
    transient = transient_noise * (1.0 - np.exp(-time / 0.0005))
    transient *= np.exp(-time / 0.0018)
    transient *= controls["impact"] * shape["transient"]
    transient *= 0.22 + 0.50 * profile.noise_mix
    sample += transient

    air = _band_noise(
        rng,
        length,
        900.0 + brightness * 1_200.0,
        2_600.0 + brightness * 2_600.0,
        sample_rate,
    )
    air *= np.exp(-time / (0.045 * decay))
    air *= controls["texture"] * shape["texture"] * 0.055
    sample += air

    sample *= profile.gain * gain_jitter
    return _finish(sample, sample_rate)


def post_process(
    audio: np.ndarray, effects: ThemeEffects | None, sample_rate: int
) -> np.ndarray:
    """Add two short filtered echoes for controlled synthetic atmosphere."""
    controls = _controls(effects)
    space = controls["space"]
    if space <= 0.0:
        return audio.copy()

    result = audio.copy()
    for delay_ms, gain in ((17, 0.42), (41, 0.22)):
        delay = int(round(sample_rate * delay_ms / 1_000.0))
        if delay >= result.size:
            continue
        tail = np.zeros_like(result)
        tail[delay:] = result[:-delay]
        tail = _lowpass(tail, 2_600.0 + space * 1_400.0, sample_rate)
        result += tail * gain * space
    return result


__all__ = ["RENDERER", "post_process", "render_event"]
