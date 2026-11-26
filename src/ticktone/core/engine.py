"""Public Ticktone engine orchestration."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

from ticktone.audio import AudioBuffer, AudioConfig, export_wav, synthesize
from ticktone.core.timing import RhythmConfig, TimingConfig, apply_timing
from ticktone.mapping import DEFAULT_MAPPING, CharacterMapper
from ticktone.modes import Natural
from ticktone.profiles import DEFAULT_PROFILES, SoundProfile, validate_profiles
from ticktone.themes.base import SoundTheme, ThemeEffects


class Ticktone:
    """Generate subtle procedural sound sequences from text.

    The engine is deterministic: identical text and configuration produce
    identical audio. It does not perform playback or depend on audio hardware.
    """

    def __init__(
        self,
        *,
        profiles: Mapping[str, SoundProfile] | None = None,
        timing: TimingConfig | None = None,
        audio: AudioConfig | None = None,
        mapper: CharacterMapper | None = None,
        mode: Natural | None = None,
        theme: SoundTheme | None = None,
    ) -> None:
        """Create an engine with optional sound mode, theme, and overrides."""
        if mode is not None and theme is not None:
            raise ValueError("Use either mode= or theme=, not both.")

        self._mode = mode if mode is not None else Natural()
        self._theme = theme
        self._rhythm: RhythmConfig | None = None
        self._effects: ThemeEffects | None = None

        if theme is not None:
            sound_config = theme.config()
        else:
            sound_config = self._mode.config()

        merged_profiles = dict(DEFAULT_PROFILES)
        merged_profiles.update(sound_config.profiles)
        if profiles is not None:
            merged_profiles.update(profiles)

        self._profiles = validate_profiles(merged_profiles)
        self._timing = timing if timing is not None else sound_config.timing
        self._rhythm = sound_config.rhythm
        self._effects = sound_config.effects
        self._renderer = sound_config.renderer
        self._audio = audio if audio is not None else AudioConfig()
        self._mapper = mapper if mapper is not None else CharacterMapper()
        if isinstance(self._mapper, CharacterMapper):
            self._mapper.validate_profile_names(self._profiles)
            self._mapping = self._mapper.profile
        else:
            self._mapping = DEFAULT_MAPPING

    def generate(self, text: str, *, speed: float = 1.0) -> AudioBuffer:
        """Generate audio with optional per-call pacing.

        ``speed`` ranges from 0.5 to 2.0 and scales spacing only, leaving event
        durations, pitch, and the selected sound mode or theme unchanged.
        """
        events = self._mapper.map(text)
        timed_events, total_duration = apply_timing(
            events,
            self._profiles,
            self._timing,
            self._rhythm,
            speed=speed,
            space_profile=self._mapping.space_profile,
            punctuation_profile=self._mapping.punctuation_profile,
        )
        return synthesize(
            timed_events,
            self._profiles,
            self._audio,
            total_duration,
            self._effects,
            renderer=self._renderer,
        )

    def export(self, audio: AudioBuffer, path: str | Path) -> Path:
        """Export an audio buffer as a 16-bit mono WAV file."""
        return export_wav(audio, path)


__all__ = ["Ticktone"]
