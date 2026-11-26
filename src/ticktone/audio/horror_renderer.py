"""Dedicated dark industrial renderer for the Retro Horror theme."""

from __future__ import annotations

import math

import numpy as np
from scipy import signal

from ticktone.mapping import SoundEvent
from ticktone.profiles import SoundProfile
from ticktone.themes.base import ThemeEffects

_TWO_PI = 2.0 * math.pi
RENDERER = "retro_horror"

_NEUTRAL_CONTROLS: dict[str, float] = {
    "drive": 0.25,
    "detune": 0.012,
    "wobble": 0.50,
    "body": 1.0,
    "resonance": 1.0,
    "impact": 1.0,
    "detail": 1.0,
    "static": 0.15,
    "space": 0.15,
    "decay": 1.15,
}


def _controls(effects: ThemeEffects | None) -> dict[str, float]:
    """Return horror controls with neutral fallbacks for direct rendering."""
    if effects is None:
        return dict(_NEUTRAL_CONTROLS)
    return {
        "drive": effects.drive,
        "detune": effects.detune,
        "wobble": effects.wobble,
        "body": effects.body_gain,
        "resonance": effects.resonance_gain,
        "impact": effects.impact_gain,
        "detail": effects.detail_gain,
        "static": effects.static_texture,
        "space": effects.space_mix,
        "decay": effects.decay_scale,
    }


def _noise(
    rng: np.random.Generator,
    length: int,
    low_hz: float,
    high_hz: float,
    sample_rate: int,
) -> np.ndarray:
    """Return unit-RMS band-passed noise for industrial grinding texture."""
    data = rng.standard_normal(length)
    data -= data.mean()
    nyquist = sample_rate * 0.5
    low = float(np.clip(low_hz, 40.0, nyquist * 0.80))
    high = float(np.clip(high_hz, low + 40.0, nyquist * 0.95))
    sos = signal.butter(2, [low, high], btype="band", output="sos", fs=sample_rate)
    filtered = signal.sosfilt(sos, data)
    rms = float(np.sqrt(np.mean(filtered**2)))
    if rms > 0.0:
        filtered /= rms
    return filtered


def _lowpass(data: np.ndarray, cutoff: float, sample_rate: int) -> np.ndarray:
    """Apply a dark low-pass filter used by the degradation chain."""
    nyquist = sample_rate * 0.5
    safe_cutoff = float(np.clip(cutoff, 120.0, nyquist * 0.95))
    sos = signal.butter(1, safe_cutoff, btype="low", output="sos", fs=sample_rate)
    return signal.sosfilt(sos, data)


def _finish(sample: np.ndarray, sample_rate: int) -> np.ndarray:
    """Remove DC offset and fade the event boundary."""
    result = sample - sample.mean()
    fade = min(max(1, int(round(0.004 * sample_rate))), max(1, result.size // 4))
    if fade > 1:
        curve = 0.5 - 0.5 * np.cos(np.pi * np.arange(fade) / (fade - 1))
        result[-fade:] *= curve[::-1]
    return result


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
    """Render one unstable, distorted mechanical impact.

    ``event`` exposes context metadata and is intentionally unused for now.
    """
    controls = _controls(effects)
    time = np.arange(length, dtype=np.float64) / sample_rate
    decay = controls["decay"]
    drive = controls["drive"]
    detune = controls["detune"]
    wobble = controls["wobble"]

    frequency = max(60.0, profile.tone_hz * 0.72)
    if profile.name in ("sharp", "punctuation"):
        frequency *= 1.15
    elif profile.name in ("vowel", "soft"):
        frequency *= 0.90
    elif profile.name in ("muted", "unknown"):
        frequency *= 0.80

    modulation = (
        wobble * 0.06 * np.sin(_TWO_PI * (2.3 + 0.17 * (index % 4)) * time + index)
    )
    instantaneous = frequency * (1.0 + 0.35 * np.exp(-time / 0.014) + modulation)
    phase = _TWO_PI * np.cumsum(instantaneous) / sample_rate

    saw = signal.sawtooth(phase)
    sub = signal.square(0.5 * phase + 0.2 * np.sin(_TWO_PI * 3.7 * time), duty=0.42)
    detuned_partial = np.sin(phase * (2.0 + detune * 18.0))
    inharmonic_partial = np.sin(phase * (3.31 + detune * 26.0) + index * 0.8)
    body = 0.75 * saw + 0.25 * sub + 0.35 * detuned_partial + 0.18 * inharmonic_partial
    body *= np.exp(-time / (0.070 * decay)) * controls["body"]

    ring = np.sin(
        phase * (2.70 + detune * 22.0) + wobble * 1.2 * np.sin(_TWO_PI * 5.1 * time)
    )
    ring *= np.exp(-time / (0.040 * decay)) * controls["resonance"] * 0.45

    grind_noise = _noise(
        rng,
        length,
        140.0,
        2_600.0 + controls["detail"] * 1_800.0,
        sample_rate,
    )
    crackle_mask = rng.random(length) < (0.02 + drive * 0.06)
    crackle = crackle_mask * rng.standard_normal(length)
    grind = 0.70 * grind_noise + 0.30 * crackle
    grind *= np.exp(-time / (0.009 + drive * 0.012))
    grind *= controls["impact"] * (0.45 + profile.noise_mix * controls["detail"])

    hold = max(2, int(round(4.0 + drive * 10.0)))
    held = np.repeat(rng.standard_normal(int(np.ceil(length / hold))), hold)[:length]
    held = _lowpass(held, 900.0 + controls["detail"] * 600.0, sample_rate)
    static = held * np.exp(-time / (0.055 * decay)) * controls["static"]

    clank = np.sin(_TWO_PI * frequency * (4.3 + detune * 30.0) * time)
    clank *= np.exp(-time / 0.006) * controls["impact"] * 0.20

    sample = body + ring + grind + static + clank
    saturation = 1.5 + drive * 10.0
    sample = np.tanh(sample * saturation) / np.tanh(saturation)
    sample *= 1.0 - np.exp(-time / 0.0012)
    return _finish(sample * profile.gain, sample_rate)


def post_process(
    audio: np.ndarray, effects: ThemeEffects | None, sample_rate: int
) -> np.ndarray:
    """Apply degraded filtering and dark feedback after event mixing."""
    controls = _controls(effects)
    drive = controls["drive"]
    space = controls["space"]
    result = audio.copy()

    if drive > 0.0:
        levels = max(8, int(round(64.0 - drive * 48.0)))
        result = np.round(result * levels) / levels
        result = _lowpass(result, 4_200.0 - drive * 2_200.0, sample_rate)

    if space > 0.0:
        for delay_ms, gain in ((31, 0.55), (67, 0.32), (131, 0.16)):
            delay = int(round(sample_rate * delay_ms / 1_000.0))
            if delay >= result.size:
                continue
            tail = np.zeros_like(result)
            tail[delay:] = result[:-delay]
            tail = _lowpass(tail, 900.0 + space * 400.0, sample_rate)
            result += tail * gain * space

    if drive > 0.0:
        saturation = 1.0 + drive * 3.0
        result = np.tanh(result * saturation) / np.tanh(saturation)
    return result


__all__ = ["RENDERER", "post_process", "render_event"]
