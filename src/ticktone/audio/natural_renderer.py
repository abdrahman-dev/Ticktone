"""Natural-mode renderers with distinct device construction recipes."""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping

import numpy as np
from scipy import signal

from ticktone.mapping import SoundEvent
from ticktone.profiles import SoundProfile
from ticktone.themes.base import ThemeEffects

_TWO_PI = 2.0 * math.pi
_GOLDEN_RATIO = 0.6180339887498949

Renderer = Callable[
    [SoundProfile, int, int, np.random.Generator, ThemeEffects | None, int], np.ndarray
]

RENDERERS = (
    "mechanical_keyboard",
    "membrane_keyboard",
    "typewriter",
    "terminal",
    "custom",
)

_NEUTRAL_CONTROLS: dict[str, float] = {
    "body": 1.0,
    "impact": 1.0,
    "detail": 1.0,
    "resonance": 1.0,
    "decay": 1.0,
    "noise": 0.0,
    "variation": 0.0,
    "randomness": 0.0,
}


def _controls(effects: ThemeEffects | None) -> dict[str, float]:
    """Return the synthesis controls used by Natural renderers."""
    if effects is None:
        return dict(_NEUTRAL_CONTROLS)
    return {
        "body": effects.body_gain,
        "impact": effects.impact_gain,
        "detail": effects.detail_gain,
        "resonance": effects.resonance_gain,
        "decay": effects.decay_scale,
        "noise": effects.static_texture,
        "variation": effects.variation,
        "randomness": effects.randomness,
    }


def _noise(
    rng: np.random.Generator,
    length: int,
    critical: float | tuple[float, float],
    sample_rate: int,
    *,
    btype: str = "low",
    order: int = 2,
) -> np.ndarray:
    """Return unit-RMS noise filtered into the requested band."""
    data = rng.standard_normal(length)
    data -= data.mean()
    nyquist = sample_rate * 0.5
    if isinstance(critical, tuple):
        low = float(np.clip(critical[0], 40.0, nyquist * 0.90))
        high = float(np.clip(critical[1], low + 40.0, nyquist * 0.95))
        frequencies: float | list[float] = [low, high]
    else:
        frequencies = float(np.clip(critical, 40.0, nyquist * 0.95))

    sos = signal.butter(order, frequencies, btype=btype, output="sos", fs=sample_rate)
    filtered = signal.sosfilt(sos, data)
    rms = float(np.sqrt(np.mean(filtered**2)))
    if rms > 0.0:
        filtered /= rms
    return filtered


def _lowpass(data: np.ndarray, cutoff: float, sample_rate: int) -> np.ndarray:
    """Apply a gentle single-pole-equivalent low-pass filter."""
    nyquist = sample_rate * 0.5
    safe_cutoff = float(np.clip(cutoff, 80.0, nyquist * 0.95))
    sos = signal.butter(1, safe_cutoff, btype="low", output="sos", fs=sample_rate)
    return signal.sosfilt(sos, data)


def _attack(time: np.ndarray, seconds: float) -> np.ndarray:
    """Return a short, smooth attack ramp."""
    return 1.0 - np.exp(-time / max(0.0006, seconds))


def _finish(sample: np.ndarray, sample_rate: int) -> np.ndarray:
    """Remove DC offset and fade the final few milliseconds to zero."""
    result = sample - sample.mean()
    fade = min(max(1, int(round(0.004 * sample_rate))), max(1, result.size // 4))
    if fade > 1:
        curve = 0.5 - 0.5 * np.cos(np.pi * np.arange(fade) / (fade - 1))
        result[-fade:] *= curve[::-1]
    return result


def _event_gain(
    controls: Mapping[str, float], index: int, rng: np.random.Generator
) -> float:
    """Apply controlled and random differences between repeated key events."""
    gain = 1.0
    if controls["variation"] > 0.0:
        phase = _TWO_PI * ((index * _GOLDEN_RATIO) % 1.0)
        gain *= 1.0 + controls["variation"] * 0.8 * math.sin(phase)
    if controls["randomness"] > 0.0:
        gain *= 1.0 + controls["randomness"] * 0.9 * rng.uniform(-1.0, 1.0)
    return max(0.25, gain)


def _category_frequency(profile: SoundProfile, *, neutral: bool = False) -> float:
    """Return a character-category-aware contact frequency."""
    frequency = max(60.0, profile.tone_hz)
    if neutral:
        return frequency
    if profile.name in ("sharp", "punctuation"):
        return frequency * 1.18
    if profile.name in ("vowel", "soft"):
        return frequency * 0.92
    if profile.name in ("muted", "unknown"):
        return frequency * 0.82
    return frequency


def _texture(
    controls: Mapping[str, float],
    rng: np.random.Generator,
    length: int,
    sample_rate: int,
    time: np.ndarray,
    brightness: float,
    decay: float,
) -> np.ndarray:
    """Add the subtle material texture controlled by ``noise``."""
    amount = controls["noise"]
    if amount <= 0.0:
        return np.zeros(length, dtype=np.float64)
    source = _noise(rng, length, 300.0 + brightness * 1_800.0, sample_rate)
    return source * np.exp(-time / (0.045 * decay)) * amount * 0.30


def _mechanical(
    profile: SoundProfile,
    length: int,
    sample_rate: int,
    rng: np.random.Generator,
    effects: ThemeEffects | None,
    index: int,
    *,
    neutral: bool = False,
) -> np.ndarray:
    """Render a downstroke, body response, and distinct release contact."""
    controls = _controls(effects)
    time = np.arange(length, dtype=np.float64) / sample_rate
    decay = controls["decay"]
    brightness = float(np.clip(profile.brightness * controls["detail"], 0.0, 1.0))
    frequency = _category_frequency(profile, neutral=neutral)

    down_noise = _noise(
        rng,
        length,
        (1_000.0 + brightness * 4_000.0, 2_600.0 + brightness * 6_500.0),
        sample_rate,
        btype="band",
    )
    down = down_noise * np.exp(-time / (0.0028 + 0.002 * decay))
    down *= controls["impact"] * (0.30 + 0.85 * profile.noise_mix)

    drop = frequency * 0.10
    phase = _TWO_PI * (frequency * time + drop * 0.006 * (1.0 - np.exp(-time / 0.006)))
    body = 0.85 * np.sin(phase) + 0.28 * np.sin(2.01 * phase)
    body *= np.exp(-time / (0.035 * decay)) * controls["body"]

    resonance_hz = min(frequency * (2.3 + 1.2 * brightness), sample_rate * 0.42)
    resonance = np.sin(
        _TWO_PI * resonance_hz * time + 0.4 * np.sin(_TWO_PI * 4.1 * time)
    )
    resonance *= np.exp(-time / (0.016 * decay)) * controls["resonance"] * 0.18

    release_offset = 0.052 + 0.006 * (profile.name == "punctuation")
    release_at = min(time[-1] * 0.62, release_offset * decay)
    release_time = np.maximum(0.0, time - release_at)
    release_noise = _noise(
        rng,
        length,
        (1_800.0 + brightness * 4_800.0, 3_200.0 + brightness * 8_000.0),
        sample_rate,
        btype="band",
    )
    release = release_noise * np.exp(-release_time / 0.005)
    release *= (release_time > 0.0) * controls["impact"]
    release *= 0.32 if neutral or profile.name not in ("sharp", "punctuation") else 0.44

    sample = down + body + resonance + release
    sample += _texture(controls, rng, length, sample_rate, time, brightness, decay)
    sample *= _attack(time, 0.0012)
    sample *= profile.gain * _event_gain(controls, index, rng)
    return _finish(sample, sample_rate)


def _membrane(
    profile: SoundProfile,
    length: int,
    sample_rate: int,
    rng: np.random.Generator,
    effects: ThemeEffects | None,
    index: int,
) -> np.ndarray:
    """Render a soft, damped contact with little resonant character."""
    controls = _controls(effects)
    time = np.arange(length, dtype=np.float64) / sample_rate
    decay = controls["decay"]
    brightness = float(np.clip(profile.brightness * controls["detail"], 0.0, 1.0))
    frequency = _category_frequency(profile) * 0.78

    contact_noise = _noise(
        rng, length, 320.0 + brightness * 900.0, sample_rate, order=3
    )
    contact = contact_noise * np.exp(-time / (0.006 + 0.003 * decay))
    contact *= controls["impact"] * (0.30 + 0.60 * profile.noise_mix)

    drop = frequency * 0.22
    phase = _TWO_PI * (frequency * time + drop * 0.008 * (1.0 - np.exp(-time / 0.008)))
    body = np.sin(phase) * np.exp(-time / (0.028 * decay))
    body *= controls["body"] * 0.90

    skin = np.sin(_TWO_PI * frequency * 1.6 * time)
    skin *= np.exp(-time / (0.012 * decay)) * controls["resonance"] * 0.06

    sample = contact * 0.75 + body + skin
    texture = _texture(controls, rng, length, sample_rate, time, brightness, decay)
    sample += _lowpass(texture, 1_200.0, sample_rate)
    sample *= _attack(time, 0.0025)
    sample *= profile.gain * _event_gain(controls, index, rng)
    return _finish(sample, sample_rate)


def _typewriter(
    profile: SoundProfile,
    length: int,
    sample_rate: int,
    rng: np.random.Generator,
    effects: ThemeEffects | None,
    index: int,
) -> np.ndarray:
    """Render a metallic hammer strike and a later return mechanism."""
    controls = _controls(effects)
    time = np.arange(length, dtype=np.float64) / sample_rate
    decay = controls["decay"]
    brightness = float(np.clip(profile.brightness * controls["detail"], 0.0, 1.0))
    frequency = _category_frequency(profile) * 0.92

    strike_noise = _noise(
        rng,
        length,
        (2_000.0 + brightness * 3_500.0, 3_800.0 + brightness * 7_000.0),
        sample_rate,
        btype="band",
    )
    strike = strike_noise * np.exp(-time / (0.004 + 0.002 * decay))
    strike *= controls["impact"] * (0.35 + 0.70 * profile.noise_mix)

    ratios = (1.0, 2.37, 3.91, 5.13)
    weights = (0.80, 0.45, 0.28, 0.16)
    metal = np.zeros(length, dtype=np.float64)
    for ratio, weight in zip(ratios, weights, strict=True):
        detune = 1.0 + 0.006 * ((index + int(ratio * 10)) % 3)
        metal += weight * np.sin(_TWO_PI * frequency * ratio * detune * time)
    metal *= np.exp(-time / (0.055 * decay)) * controls["resonance"] * 0.55

    thump = np.sin(_TWO_PI * frequency * 0.55 * time)
    thump *= np.exp(-time / (0.030 * decay)) * controls["body"]
    thump *= 1.20 if profile.name in ("vowel", "muted") else 0.80

    return_at = min(time[-1] * 0.70, 0.095 * decay)
    return_time = np.maximum(0.0, time - return_at)
    return_noise = _noise(
        rng,
        length,
        (1_600.0 + brightness * 4_500.0, 3_000.0 + brightness * 8_500.0),
        sample_rate,
        btype="band",
    )
    return_click = return_noise * np.exp(-return_time / 0.005)
    return_click *= (return_time > 0.0) * controls["impact"] * 0.36

    sample = strike + metal + thump + return_click
    sample += _texture(controls, rng, length, sample_rate, time, brightness, decay)
    sample *= _attack(time, 0.0010)
    sample *= profile.gain * _event_gain(controls, index, rng)
    return _finish(sample, sample_rate)


def _terminal(
    profile: SoundProfile,
    length: int,
    sample_rate: int,
    rng: np.random.Generator,
    effects: ThemeEffects | None,
    index: int,
) -> np.ndarray:
    """Render a restrained electronic pulse rather than a quiet keyboard tap."""
    controls = _controls(effects)
    time = np.arange(length, dtype=np.float64) / sample_rate
    decay = controls["decay"]
    brightness = float(np.clip(profile.brightness * controls["detail"], 0.0, 1.0))
    frequency = _category_frequency(profile)
    if profile.name in ("sharp", "punctuation"):
        frequency *= 1.45
    elif profile.name in ("vowel", "soft"):
        frequency *= 0.88

    phase = _TWO_PI * frequency * time
    pulse = signal.square(phase, duty=0.32 + 0.05 * (index % 3))
    pulse = _lowpass(pulse, 1_600.0 + brightness * 2_400.0, sample_rate)
    pulse *= np.exp(-time / (0.016 * decay)) * controls["body"] * 0.45

    tick_noise = _noise(
        rng,
        length,
        (2_400.0 + brightness * 4_000.0, 4_000.0 + brightness * 8_000.0),
        sample_rate,
        btype="band",
    )
    tick = tick_noise * np.exp(-time / 0.0018)
    tick *= controls["impact"] * (0.22 + 0.75 * profile.noise_mix)

    echo_time = np.maximum(0.0, time - 0.032 * decay)
    echo = np.sin(_TWO_PI * frequency * 1.35 * echo_time)
    echo *= np.exp(-echo_time / 0.006) * (echo_time > 0.0)
    echo *= controls["resonance"] * 0.18

    sample = pulse + tick + echo
    sample += _texture(controls, rng, length, sample_rate, time, brightness, decay)
    sample *= _attack(time, 0.0008)
    sample *= profile.gain * _event_gain(controls, index, rng)
    return _finish(sample, sample_rate)


_RENDERERS: dict[str, Renderer] = {
    "mechanical_keyboard": _mechanical,
    "membrane_keyboard": _membrane,
    "typewriter": _typewriter,
    "terminal": _terminal,
    "custom": lambda profile, length, rate, rng, effects, index: _mechanical(
        profile, length, rate, rng, effects, index, neutral=True
    ),
}


def render_event(
    renderer: str,
    profile: SoundProfile,
    length: int,
    sample_rate: int,
    rng: np.random.Generator,
    effects: ThemeEffects | None,
    index: int,
    *,
    event: SoundEvent | None = None,
) -> np.ndarray:
    """Render one event with the selected Natural construction recipe.

    ``event`` exposes context metadata and is intentionally unused for now.
    """
    try:
        render = _RENDERERS[renderer]
    except KeyError as error:
        raise ValueError(f"Unknown Natural renderer: {renderer!r}.") from error
    return render(profile, length, sample_rate, rng, effects, index)


__all__ = ["RENDERERS", "render_event"]
