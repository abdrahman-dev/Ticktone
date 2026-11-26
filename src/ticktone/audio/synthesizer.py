"""Shared synthesis infrastructure and renderer dispatch."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence

import numpy as np
from scipy import signal

from ticktone.audio.buffer import AudioBuffer
from ticktone.audio.config import AudioConfig
from ticktone.audio.cozy_renderer import RENDERER as COZY_RENDERER
from ticktone.audio.cozy_renderer import render_event as render_cozy_event
from ticktone.audio.horror_renderer import RENDERER as HORROR_RENDERER
from ticktone.audio.horror_renderer import post_process as render_horror_post
from ticktone.audio.horror_renderer import render_event as render_horror_event
from ticktone.audio.natural_renderer import RENDERERS as NATURAL_RENDERERS
from ticktone.audio.natural_renderer import render_event as render_natural_event
from ticktone.audio.scifi_renderer import RENDERER as SCIFI_RENDERER
from ticktone.audio.scifi_renderer import post_process as render_scifi_post
from ticktone.audio.scifi_renderer import render_event as render_scifi_event
from ticktone.core.timing import TimedEvent
from ticktone.mapping import SoundEvent
from ticktone.profiles import SoundProfile
from ticktone.themes.base import ThemeEffects

_TWO_PI = 2.0 * math.pi
_GLOBAL_FADE_SECONDS = 0.004
_TRANSIENT_SECONDS = 0.0020
_DETAIL_SECONDS = 0.018
_RESONANCE_SECONDS = 0.035
_PITCH_DROP_SECONDS = 0.018
_LEGACY_RENDERER = "legacy"
_KNOWN_RENDERERS = (
    "legacy",
    *NATURAL_RENDERERS,
    COZY_RENDERER,
    SCIFI_RENDERER,
    HORROR_RENDERER,
)


def _fade_curve(length: int) -> np.ndarray:
    """Return a raised-cosine fade from 0 to 1."""
    if length <= 1:
        return np.ones(length, dtype=np.float64)
    return 0.5 - 0.5 * np.cos(np.pi * np.arange(length) / (length - 1))


def _envelope(
    length: int,
    attack: float,
    release: float,
    sample_rate: int,
    *,
    decay_scale: float = 1.0,
) -> np.ndarray:
    """Build a smooth attack/decay envelope with a zero-amplitude end."""
    duration = length / sample_rate
    time = np.arange(length, dtype=np.float64) / sample_rate
    attack_seconds = max(0.0015, attack * duration)
    base_decay = (release * duration) / 2.0
    decay_seconds = max(
        0.015, base_decay if decay_scale == 1.0 else base_decay * decay_scale
    )

    attack_curve = 1.0 - np.exp(-time / attack_seconds)
    decay_curve = np.exp(-time / decay_seconds)
    envelope = attack_curve * decay_curve

    fade_samples = max(1, min(int(round(0.008 * sample_rate)), int(length * 0.15)))
    envelope[-fade_samples:] *= _fade_curve(fade_samples)[::-1]
    return envelope


def _filtered_noise(
    rng: np.random.Generator,
    length: int,
    brightness: float,
    sample_rate: int,
) -> np.ndarray:
    """Generate unit-RMS, gently low-passed noise for impact detail."""
    noise = rng.standard_normal(length)
    noise -= noise.mean()

    cutoff = 700.0 + brightness * 3_200.0
    cutoff = float(np.clip(cutoff, 200.0, sample_rate * 0.35))
    sos = signal.butter(2, cutoff, btype="low", output="sos", fs=sample_rate)
    filtered = signal.sosfilt(sos, noise)

    rms = float(np.sqrt(np.mean(filtered**2)))
    if rms > 0.0:
        filtered /= rms
    return filtered


def _body_components(
    frequency: float,
    brightness: float,
    sample_rate: int,
    time: np.ndarray,
    *,
    detune: float = 0.0,
    wobble: float = 0.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Return a low-mid body with pitch drop and a short resonance layer."""
    base_frequency = min(frequency, sample_rate * 0.25)
    drop_hz = 0.22 * base_frequency
    phase = _TWO_PI * (
        base_frequency * time
        + drop_hz * _PITCH_DROP_SECONDS * (1.0 - np.exp(-time / _PITCH_DROP_SECONDS))
    )

    body = (
        0.75 * np.sin(phase) + 0.50 * np.sin(2.0 * phase) + 0.20 * np.sin(3.0 * phase)
    )

    resonance_hz = min(base_frequency * (2.4 + 0.6 * brightness), sample_rate * 0.40)
    resonance = np.sin(_TWO_PI * resonance_hz * time)
    if detune > 0.0:
        detuned_hz = min(resonance_hz * (1.0 + detune), sample_rate * 0.45)
        modulation = wobble * np.sin(_TWO_PI * 2.3 * time)
        resonance = 0.65 * resonance + 0.55 * np.sin(
            _TWO_PI * detuned_hz * time + modulation
        )
    resonance *= np.exp(-time / _RESONANCE_SECONDS)
    return body, resonance


def _render_profile(
    profile: SoundProfile,
    length: int,
    sample_rate: int,
    rng: np.random.Generator,
    *,
    effects: ThemeEffects | None = None,
    event: SoundEvent | None = None,
) -> np.ndarray:
    """Render one weighted tap from impact, body, resonance, and detail layers.

    ``event`` exposes context metadata and is intentionally unused for now.
    """
    attack = profile.attack
    decay_scale = 1.0
    body_gain = 1.0
    resonance_gain = 1.0
    impact_gain = 1.0
    detail_gain = 1.0
    detune = 0.0
    wobble = 0.0

    if effects is not None:
        attack = min(1.0, profile.attack * effects.attack_scale)
        decay_scale = effects.decay_scale
        body_gain = effects.body_gain
        resonance_gain = effects.resonance_gain
        impact_gain = effects.impact_gain
        detail_gain = effects.detail_gain
        detune = effects.detune
        wobble = effects.wobble

    envelope = _envelope(
        length,
        attack,
        profile.release,
        sample_rate,
        decay_scale=decay_scale,
    )
    time = np.arange(length, dtype=np.float64) / sample_rate

    body, resonance = _body_components(
        profile.tone_hz,
        profile.brightness,
        sample_rate,
        time,
        detune=detune,
        wobble=wobble,
    )
    body *= body_gain
    resonance *= resonance_gain

    detail_noise = _filtered_noise(rng, length, profile.brightness, sample_rate)
    impact = detail_noise * np.exp(-time / _TRANSIENT_SECONDS)
    impact *= (0.12 + 0.50 * profile.noise_mix) * impact_gain
    detail = detail_noise * np.exp(-time / _DETAIL_SECONDS)
    detail *= (2.0 * profile.noise_mix) * detail_gain

    sample = body + 0.32 * (0.6 + profile.brightness) * resonance
    sample += impact + detail

    if effects is not None and effects.static_texture > 0.0:
        texture_brightness = max(0.12, profile.brightness * 0.45)
        texture_noise = _filtered_noise(rng, length, texture_brightness, sample_rate)
        texture = texture_noise * np.exp(-time / 0.055)
        texture *= effects.static_texture * profile.noise_mix
        sample += texture

    sample *= envelope * profile.gain
    sample -= sample.mean()
    return sample


def _saturate(audio: np.ndarray, drive: float) -> np.ndarray:
    """Apply soft analog-style saturation."""
    if drive <= 0.0:
        return audio
    gain = 1.0 + 3.0 * drive
    return np.tanh(audio * gain) / np.tanh(gain)


def _apply_space(audio: np.ndarray, space_mix: float, sample_rate: int) -> np.ndarray:
    """Add restrained dark spatial character with low-passed delay taps."""
    if space_mix <= 0.0:
        return audio

    result = audio.copy()
    sos = signal.butter(1, 1_400.0, btype="low", output="sos", fs=sample_rate)
    for delay_ms, gain in ((29, 0.55), (61, 0.34), (107, 0.20), (163, 0.11)):
        delay = int(round(sample_rate * delay_ms / 1_000.0))
        if delay >= audio.size:
            continue
        tail = np.zeros_like(audio)
        tail[delay:] = audio[:-delay]
        tail = signal.sosfilt(sos, tail)
        result += tail * gain * space_mix
    return result


def synthesize(
    events: Sequence[TimedEvent],
    profiles: Mapping[str, SoundProfile],
    config: AudioConfig,
    total_duration: float,
    effects: ThemeEffects | None = None,
    *,
    renderer: str = _LEGACY_RENDERER,
) -> AudioBuffer:
    """Mix placed events using the selected deterministic rendering recipe."""
    if renderer not in _KNOWN_RENDERERS:
        options = ", ".join(_KNOWN_RENDERERS)
        raise ValueError(f"Unknown renderer: {renderer!r}. Use {options}.")
    if not math.isfinite(total_duration) or total_duration < 0.0:
        raise ValueError("Total duration must be finite and non-negative.")

    rng = np.random.default_rng(config.seed)
    sample_count = int(round(total_duration * config.sample_rate))
    audio = np.zeros(sample_count, dtype=np.float64)

    for timed in events:
        profile = profiles.get(timed.event.profile)
        if profile is None:
            raise ValueError(f"Unknown sound profile: {timed.event.profile!r}")
        if profile.gain <= 0.0 or timed.duration <= 0.0:
            continue

        start = int(round(timed.start * config.sample_rate))
        length = int(round(timed.duration * config.sample_rate))
        if start >= sample_count or length <= 0:
            continue

        end = min(start + length, sample_count)
        if renderer == COZY_RENDERER:
            event_audio = render_cozy_event(
                profile,
                end - start,
                config.sample_rate,
                rng,
                effects,
                timed.event.index,
                event=timed.event,
            )
        elif renderer == SCIFI_RENDERER:
            event_audio = render_scifi_event(
                profile,
                end - start,
                config.sample_rate,
                rng,
                effects,
                timed.event.index,
                event=timed.event,
            )
        elif renderer == HORROR_RENDERER:
            event_audio = render_horror_event(
                profile,
                end - start,
                config.sample_rate,
                rng,
                effects,
                timed.event.index,
                event=timed.event,
            )
        elif renderer in NATURAL_RENDERERS:
            event_audio = render_natural_event(
                renderer,
                profile,
                end - start,
                config.sample_rate,
                rng,
                effects,
                timed.event.index,
                event=timed.event,
            )
        else:
            event_audio = _render_profile(
                profile,
                end - start,
                config.sample_rate,
                rng,
                effects=effects,
                event=timed.event,
            )

            if effects is not None:
                if effects.variation > 0.0:
                    phase = _TWO_PI * ((timed.event.index * 0.6180339887498949) % 1.0)
                    event_audio *= 1.0 + effects.variation * 0.10 * math.sin(phase)
                if effects.randomness > 0.0:
                    event_rng = np.random.default_rng([config.seed, timed.event.index])
                    event_audio *= 1.0 + effects.randomness * 0.12 * event_rng.uniform(
                        -1.0, 1.0
                    )

        audio[start:end] += event_audio

    if renderer == HORROR_RENDERER:
        audio = render_horror_post(audio, effects, config.sample_rate)
    elif renderer == SCIFI_RENDERER:
        audio = render_scifi_post(audio, effects, config.sample_rate)
    elif renderer not in (COZY_RENDERER, SCIFI_RENDERER) and effects is not None:
        audio = _saturate(audio, effects.drive)
        audio = _apply_space(audio, effects.space_mix, config.sample_rate)

    peak = float(np.max(np.abs(audio))) if audio.size else 0.0
    if peak > config.peak_limit:
        audio *= config.peak_limit / peak
    audio *= config.amplitude

    if audio.size:
        fade = min(
            max(1, int(round(_GLOBAL_FADE_SECONDS * config.sample_rate))),
            max(1, audio.size // 2),
        )
        audio[:fade] *= _fade_curve(fade)
        audio[-fade:] *= _fade_curve(fade)[::-1]

    return AudioBuffer(samples=audio.astype(np.float32), sample_rate=config.sample_rate)


__all__ = ["synthesize"]
