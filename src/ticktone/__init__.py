"""Ticktone: universal, lightweight procedural text-to-sound engine.

Ticktone converts text into subtle, mechanically inspired audio sequences. It
is not a text-to-speech system and does not reproduce spoken language.
"""

from ticktone.audio import AudioBuffer, AudioConfig, export_wav, synthesize
from ticktone.core.engine import Ticktone
from ticktone.core.timing import RhythmConfig, TimedEvent, TimingConfig, apply_timing
from ticktone.mapping import (
    DEFAULT_MAPPING,
    CharacterGroup,
    CharacterMapper,
    MappingProfile,
    SoundEvent,
    map_text,
)
from ticktone.modes import Natural
from ticktone.profiles import DEFAULT_PROFILES, SoundProfile, validate_profiles
from ticktone.themes import Cozy, RetroHorror, SciFi

__all__ = [
    "AudioBuffer",
    "AudioConfig",
    "CharacterGroup",
    "Cozy",
    "CharacterMapper",
    "DEFAULT_MAPPING",
    "DEFAULT_PROFILES",
    "Natural",
    "MappingProfile",
    "RetroHorror",
    "RhythmConfig",
    "SciFi",
    "SoundEvent",
    "SoundProfile",
    "Ticktone",
    "TimedEvent",
    "TimingConfig",
    "apply_timing",
    "export_wav",
    "map_text",
    "synthesize",
    "validate_profiles",
]
