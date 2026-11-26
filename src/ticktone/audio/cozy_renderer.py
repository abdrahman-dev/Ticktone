"""Dedicated warm, soft, tactile renderer for the Cozy theme."""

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
RENDERER = "cozy"

_NEUTRAL_CONTROLS: dict[str, float] = {
    "body": 1.0,
    "impact": 0.70,
    "detail": 0.60,
    "resonance": 0.85,
    "texture": 0.10,
    "decay": 1.05,
    "variation": 0.10,
    "randomness": 0.06,
}


def _controls(effects: ThemeEffects | None) -> dict[str, float]:
    """Return cozy controls with neutral fallbacks for direct rendering."""
    if effects is None:
        return dict(_NEUTRAL_CONTROLS)
    return {
        "body": effects.body_gain,
        "impact": effects.impact_gain,
        "detail": effects.detail_gain,
        "resonance": effects.resonance_gain,
        "texture": effects.static_texture,
        "decay": effects.decay_scale,
        "variation": effects.variation,
        "randomness": effects.randomness,
    }


def _noise(
    rng: np.random.Generator,
    length: int,
    critical: float | tuple[float, float],
    sample_rate: int,
    *,
    order: int = 2,
) -> np.ndarray:
    """Return unit-RMS noise filtered into a gentle, rounded band."""
    data = rng.standard_normal(length)
    data -= data.mean()
    nyquist = sample_rate * 0.5
    if isinstance(critical, tuple):
        low = float(np.clip(critical[0], 40.0, nyquist * 0.80))
        high = float(np.clip(critical[1], low + 40.0, nyquist * 0.90))
        frequencies: float | list[float] = [low, high]
        btype = "band"
    else:
        frequencies = float(np.clip(critical, 40.0, nyquist * 0.90))
        btype = "low"

    sos = signal.butter(order, frequencies, btype=btype, output="sos", fs=sample_rate)
    filtered = signal.sosfilt(sos, data)
    rms = float(np.sqrt(np.mean(filtered**2)))
    if rms > 0.0:
        filtered /= rms
    return filtered


def _finish(sample: np.ndarray, sample_rate: int) -> np.ndarray:
    """Remove DC offset and fade the event ending smoothly."""
    result = sample - sample.mean()
    fade = min(max(1, int(round(0.005 * sample_rate))), max(1, result.size // 4))
    if fade > 1:
        curve = 0.5 - 0.5 * np.cos(np.pi * np.arange(fade) / (fade - 1))
        result[-fade:] *= curve[::-1]
    return result


def _event_variation(
    controls: Mapping[str, float], index: int, rng: np.random.Generator
) -> tuple[float, float]:
    """Return organic gain and frequency differences between repeated events."""
    phase = _TWO_PI * ((index * _GOLDEN_RATIO) % 1.0)
    gain = 1.0 + controls["variation"] * 0.14 * math.sin(phase)
    frequency = 1.0 + controls["variation"] * 0.025 * math.sin(phase + 1.1)

    if controls["randomness"] > 0.0:
        gain *= 1.0 + controls["randomness"] * 0.10 * rng.uniform(-1.0, 1.0)
        frequency *= 1.0 + controls["randomness"] * 0.015 * rng.uniform(-1.0, 1.0)

    return max(0.55, gain), max(0.90, frequency)


def _category_shape(profile_name: str) -> dict[str, float]:
    """Return warm character-category shaping for one event class."""
    shapes: dict[str, dict[str, float]] = {
        "sharp": {
            "frequency": 1.08,
            "body": 0.95,
            "transient": 1.20,
            "resonance": 0.85,
            "texture": 0.90,
            "decay": 0.88,
        },
        "soft": {
            "frequency": 0.93,
            "body": 0.90,
            "transient": 0.65,
            "resonance": 0.95,
            "texture": 1.25,
            "decay": 1.05,
        },
        "vowel": {
            "frequency": 0.90,
            "body": 1.25,
            "transient": 0.55,
            "resonance": 1.20,
            "texture": 0.85,
            "decay": 1.10,
        },
        "muted": {
            "frequency": 0.85,
            "body": 1.05,
            "transient": 0.45,
            "resonance": 0.75,
            "texture": 0.80,
            "decay": 0.82,
        },
        "punctuation": {
            "frequency": 1.05,
            "body": 1.00,
            "transient": 1.05,
            "resonance": 1.00,
            "texture": 1.00,
            "decay": 1.00,
        },
        "digit": {
            "frequency": 1.00,
            "body": 1.05,
            "transient": 0.90,
            "resonance": 1.00,
            "texture": 0.95,
            "decay": 0.95,
        },
        "unknown": {
            "frequency": 0.88,
            "body": 0.90,
            "transient": 0.55,
            "resonance": 0.80,
            "texture": 0.85,
            "decay": 0.88,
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
    """Render one soft tactile contact with a rounded wooden body.

    ``event`` exposes context metadata and is intentionally unused for now.
    """
    controls = _controls(effects)
    shape = _category_shape(profile.name)
    time = np.arange(length, dtype=np.float64) / sample_rate
    gain, frequency_jitter = _event_variation(controls, index, rng)

    decay = controls["decay"] * shape["decay"]
    brightness = float(np.clip(profile.brightness * controls["detail"], 0.0, 1.0))
    frequency = max(60.0, profile.tone_hz) * shape["frequency"] * frequency_jitter

    attack = 1.0 - np.exp(-time / 0.0032)

    knock_noise = _noise(
        rng,
        length,
        (260.0 + brightness * 700.0, 900.0 + brightness * 1_500.0),
        sample_rate,
        order=2,
    )
    knock = knock_noise * attack * np.exp(-time / (0.010 + 0.004 * decay))
    knock *= controls["impact"] * shape["transient"] * (0.25 + 0.75 * profile.noise_mix)

    drop = frequency * 0.10
    phase = _TWO_PI * (frequency * time + drop * 0.008 * (1.0 - np.exp(-time / 0.008)))
    body = np.sin(phase) + 0.22 * np.sin(2.0 * phase + 0.3)
    body *= np.exp(-time / (0.050 * decay))
    body *= controls["body"] * shape["body"]

    resonance_hz = min(frequency * (1.9 + 0.3 * brightness), sample_rate * 0.30)
    resonance = np.sin(
        _TWO_PI * resonance_hz * time + 0.35 * np.sin(_TWO_PI * 3.7 * time + index)
    )
    resonance *= np.exp(-time / (0.032 * decay))
    resonance *= controls["resonance"] * shape["resonance"] * 0.22

    texture_noise = _noise(
        rng, length, 380.0 + brightness * 800.0, sample_rate, order=3
    )
    texture = texture_noise * np.exp(-time / (0.060 * decay))
    texture *= controls["texture"] * shape["texture"] * 0.12

    sample = knock + body + resonance + texture

    if profile.name == "punctuation":
        settle_time = np.maximum(0.0, time - 0.038 * decay)
        settle_noise = _noise(
            rng, length, 300.0 + brightness * 500.0, sample_rate, order=2
        )
        settle = settle_noise * np.exp(-settle_time / (0.014 * decay))
        settle *= (settle_time > 0.0) * controls["impact"] * 0.22
        sample += settle

    sample *= attack
    sample *= profile.gain * gain
    return _finish(sample, sample_rate)


__all__ = ["RENDERER", "render_event"]
