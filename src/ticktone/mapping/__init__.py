"""Deterministic character-to-profile mapping."""

from __future__ import annotations

import string
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from types import MappingProxyType

from ticktone.profiles import DEFAULT_PROFILES

SHARP_CONSONANTS = frozenset("tkpcqx")
SOFT_CONSONANTS = frozenset("sfhzv")
VOWELS = frozenset("aeiou")
MUTED_CONSONANTS = frozenset("bdgmnlrwyj")
PUNCTUATION = frozenset(string.punctuation)


@dataclass(frozen=True, slots=True)
class SoundEvent:
    """A sound profile request with lightweight character and word context."""

    index: int
    character: str
    profile: str
    word_index: int = -1
    position: str = "standalone"
    repeat_count: int = 1


@dataclass(frozen=True, slots=True)
class CharacterGroup:
    """An ordered rule that maps a set of characters to one profile name."""

    profile: str
    characters: frozenset[str]

    def __post_init__(self) -> None:
        """Validate and freeze the character set."""
        if not isinstance(self.profile, str) or not self.profile:
            raise ValueError("Character group profile must be a non-empty string.")
        if isinstance(self.characters, str):
            characters = frozenset(self.characters)
        elif isinstance(self.characters, Collection):
            characters = frozenset(self.characters)
        else:
            raise ValueError("Character group characters must be a collection.")
        for character in characters:
            if not isinstance(character, str) or len(character) != 1:
                raise ValueError("Character group entries must be single characters.")
        object.__setattr__(self, "characters", characters)


@dataclass(frozen=True, slots=True)
class MappingProfile:
    """Reusable, ordered character mapping rules for a sound identity."""

    name: str
    groups: tuple[CharacterGroup, ...]
    overrides: Mapping[str, str]
    space_profile: str = "space"
    punctuation_profile: str = "punctuation"
    digit_profile: str = "digit"
    unknown_profile: str = "unknown"

    def __post_init__(self) -> None:
        """Validate and freeze mapping rules."""
        if not isinstance(self.name, str) or not self.name:
            raise ValueError("Mapping profile name must not be empty.")

        groups = tuple(self.groups)
        for group in groups:
            if not isinstance(group, CharacterGroup):
                raise ValueError(
                    "Mapping groups must contain CharacterGroup instances."
                )
        object.__setattr__(self, "groups", groups)

        if not isinstance(self.overrides, Mapping):
            raise ValueError("Mapping overrides must be a mapping.")
        checked: dict[str, str] = {}
        for character, profile_name in self.overrides.items():
            if len(character) != 1:
                raise ValueError("Override keys must be single characters.")
            if not isinstance(profile_name, str) or not profile_name:
                raise ValueError("Override profiles must be non-empty strings.")
            checked[character.casefold()] = profile_name
        object.__setattr__(self, "overrides", MappingProxyType(checked))

        for field_name in (
            "space_profile",
            "punctuation_profile",
            "digit_profile",
            "unknown_profile",
        ):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value:
                raise ValueError(f"Mapping {field_name} must be a non-empty string.")


DEFAULT_MAPPING = MappingProfile(
    name="default",
    groups=(
        CharacterGroup("sharp", SHARP_CONSONANTS),
        CharacterGroup("soft", SOFT_CONSONANTS),
        CharacterGroup("vowel", VOWELS),
        CharacterGroup("muted", MUTED_CONSONANTS),
    ),
    overrides={},
)


def _valid_profile_names(
    valid_profiles: Collection[str] | None,
) -> frozenset[str]:
    """Return the profile names available for mapping validation."""
    if valid_profiles is None:
        return frozenset(DEFAULT_PROFILES)
    return frozenset(valid_profiles)


def _check_profile_name(name: str, valid: frozenset[str], label: str) -> None:
    """Raise a consistent error for an unavailable profile name."""
    if name not in valid:
        raise ValueError(f"Unknown profile for {label}: {name!r}")


def _validate_mapping_profile(profile: MappingProfile, valid: frozenset[str]) -> None:
    """Validate all profile references declared by a mapping profile."""
    for group in profile.groups:
        _check_profile_name(group.profile, valid, "mapping group")
    for field_name in (
        "space_profile",
        "punctuation_profile",
        "digit_profile",
        "unknown_profile",
    ):
        _check_profile_name(getattr(profile, field_name), valid, "mapping boundary")


def _context_metadata(text: str) -> list[tuple[int, str, int]]:
    """Return word index, position, and repeat count for each character.

    Whitespace and punctuation are standalone boundaries. Word indices are
    assigned only when a regular character appears, so leading, trailing, and
    consecutive boundaries never consume an index. Punctuation ends the current
    word, and consecutive punctuation does not create extra word indices. A
    one-character regular word is ``standalone`` because it is both its first
    and last character.
    """
    metadata: list[tuple[int, str, int]] = [(-1, "standalone", 1)] * len(text)
    word_members: list[int] = []
    current_word: int | None = None
    next_word = 0
    last_key: str | None = None
    repeat_count = 0

    def close_word() -> None:
        nonlocal current_word, word_members
        if word_members:
            last = len(word_members) - 1
            for offset, event_index in enumerate(word_members):
                if last == 0:
                    position = "standalone"
                elif offset == 0:
                    position = "word_start"
                elif offset == last:
                    position = "word_end"
                else:
                    position = "middle"
                word_index, _, repeat = metadata[event_index]
                metadata[event_index] = (word_index, position, repeat)
        current_word = None
        word_members = []

    for index, character in enumerate(text):
        key = character.casefold()
        if key == last_key:
            repeat_count += 1
        else:
            repeat_count = 1
            last_key = key

        if character.isspace() or character in PUNCTUATION:
            close_word()
            metadata[index] = (-1, "standalone", repeat_count)
            continue

        if current_word is None:
            current_word = next_word
            next_word += 1
        word_members.append(index)
        metadata[index] = (current_word, "standalone", repeat_count)

    close_word()
    return metadata


class CharacterMapper:
    """Map characters to sound profile names.

    Mapping is deterministic. Rules come from a reusable ``MappingProfile``,
    and per-character overrides take precedence over groups.
    """

    def __init__(
        self,
        overrides: Mapping[str, str] | None = None,
        *,
        profile: MappingProfile | None = None,
        valid_profiles: Collection[str] | None = None,
    ) -> None:
        """Validate and store mapping rules and optional overrides."""
        self._profile = profile if profile is not None else DEFAULT_MAPPING
        if not isinstance(self._profile, MappingProfile):
            raise ValueError("profile must be a MappingProfile.")

        valid = _valid_profile_names(valid_profiles)
        _validate_mapping_profile(self._profile, valid)

        if overrides is not None and not isinstance(overrides, Mapping):
            raise ValueError("Overrides must be a mapping.")
        checked: dict[str, str] = {}
        for source in (self._profile.overrides, overrides or {}):
            for character, profile_name in source.items():
                if len(character) != 1:
                    raise ValueError("Override keys must be single characters.")
                _check_profile_name(profile_name, valid, "override")
                checked[character.casefold()] = profile_name
        self._overrides = MappingProxyType(checked)

        self._groups = tuple(
            (
                frozenset(character.casefold() for character in group.characters),
                group.profile,
            )
            for group in self._profile.groups
        )

    @property
    def profile(self) -> MappingProfile:
        """Return the reusable mapping profile used by this mapper."""
        return self._profile

    def validate_profile_names(self, valid_profiles: Collection[str]) -> None:
        """Validate mapping references against an engine's final profile set."""
        valid = _valid_profile_names(valid_profiles)
        _validate_mapping_profile(self._profile, valid)
        for profile_name in self._overrides.values():
            _check_profile_name(profile_name, valid, "override")

    def profile_for(self, character: str) -> str:
        """Return the profile name for a single character."""
        if len(character) != 1:
            raise ValueError("Expected a single character.")

        key = character.casefold()
        if key in self._overrides:
            return self._overrides[key]
        if character.isspace():
            return self._profile.space_profile
        for characters, profile_name in self._groups:
            if key in characters:
                return profile_name
        if character in PUNCTUATION:
            return self._profile.punctuation_profile
        if character.isdigit():
            return self._profile.digit_profile
        return self._profile.unknown_profile

    def map(self, text: str) -> list[SoundEvent]:
        """Convert text into ordered sound events with context metadata."""
        if not isinstance(text, str):
            raise TypeError("text must be a string.")

        metadata = _context_metadata(text)
        events: list[SoundEvent] = []
        for index, (character, (word_index, position, repeat_count)) in enumerate(
            zip(text, metadata, strict=True)
        ):
            events.append(
                SoundEvent(
                    index=index,
                    character=character,
                    profile=self.profile_for(character),
                    word_index=word_index,
                    position=position,
                    repeat_count=repeat_count,
                )
            )
        return events


def map_text(
    text: str,
    overrides: Mapping[str, str] | None = None,
    *,
    profile: MappingProfile | None = None,
    valid_profiles: Collection[str] | None = None,
) -> list[SoundEvent]:
    """Convenience function for one-off character mapping."""
    return CharacterMapper(
        overrides, profile=profile, valid_profiles=valid_profiles
    ).map(text)


__all__ = [
    "CharacterGroup",
    "CharacterMapper",
    "DEFAULT_MAPPING",
    "MUTED_CONSONANTS",
    "MappingProfile",
    "PUNCTUATION",
    "SHARP_CONSONANTS",
    "SOFT_CONSONANTS",
    "SoundEvent",
    "VOWELS",
    "map_text",
]
