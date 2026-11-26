"""Unit tests for deterministic character and word context metadata."""

from dataclasses import replace

from ticktone.mapping import (
    DEFAULT_MAPPING,
    CharacterGroup,
    CharacterMapper,
    MappingProfile,
    SoundEvent,
    map_text,
)
from ticktone.profiles import DEFAULT_PROFILES


def _shape(
    events: list[SoundEvent],
) -> list[tuple[str, str, int, str, int]]:
    """Return comparable context fields for mapping assertions."""
    return [
        (
            event.character,
            event.profile,
            event.word_index,
            event.position,
            event.repeat_count,
        )
        for event in events
    ]


def test_single_character_input() -> None:
    """A one-character word is standalone and keeps its word index."""
    assert _shape(CharacterMapper().map("a")) == [("a", "vowel", 0, "standalone", 1)]
    assert _shape(CharacterMapper().map("!")) == [
        ("!", "punctuation", -1, "standalone", 1)
    ]


def test_normal_word_positions() -> None:
    """Word positions and repeated letters are assigned inside a word."""
    events = CharacterMapper().map("hello")

    assert _shape(events) == [
        ("h", "soft", 0, "word_start", 1),
        ("e", "vowel", 0, "middle", 1),
        ("l", "muted", 0, "middle", 1),
        ("l", "muted", 0, "middle", 2),
        ("o", "vowel", 0, "word_end", 1),
    ]
    assert map_text("hello") == events


def test_repeated_letters() -> None:
    """Consecutive identical letters increment the repeat count."""
    assert [event.repeat_count for event in CharacterMapper().map("book")] == [
        1,
        1,
        2,
        1,
    ]


def test_case_insensitive_repetition() -> None:
    """Casefolding makes repeated letters count across upper and lower case."""
    assert _shape(CharacterMapper().map("AAa")) == [
        ("A", "vowel", 0, "word_start", 1),
        ("A", "vowel", 0, "middle", 2),
        ("a", "vowel", 0, "word_end", 3),
    ]


def test_repeat_count_resets_at_word_boundary() -> None:
    """A repeated letter in a later word starts a new run."""
    assert [event.repeat_count for event in CharacterMapper().map("aa aa")] == [
        1,
        2,
        1,
        1,
        2,
    ]


def test_multiple_words_with_punctuation_between_them() -> None:
    """Punctuation is standalone and ends the preceding word."""
    assert _shape(CharacterMapper().map("Hi! Hi")) == [
        ("H", "soft", 0, "word_start", 1),
        ("i", "vowel", 0, "word_end", 1),
        ("!", "punctuation", -1, "standalone", 1),
        (" ", "space", -1, "standalone", 1),
        ("H", "soft", 1, "word_start", 1),
        ("i", "vowel", 1, "word_end", 1),
    ]


def test_leading_trailing_and_consecutive_whitespace() -> None:
    """Whitespace boundaries never consume a word index."""
    assert _shape(CharacterMapper().map("  Hi  Bye ")) == [
        (" ", "space", -1, "standalone", 1),
        (" ", "space", -1, "standalone", 2),
        ("H", "soft", 0, "word_start", 1),
        ("i", "vowel", 0, "word_end", 1),
        (" ", "space", -1, "standalone", 1),
        (" ", "space", -1, "standalone", 2),
        ("B", "muted", 1, "word_start", 1),
        ("y", "muted", 1, "middle", 1),
        ("e", "vowel", 1, "word_end", 1),
        (" ", "space", -1, "standalone", 1),
    ]


def test_consecutive_punctuation() -> None:
    """Repeated punctuation stays standalone and creates no extra word index."""
    assert _shape(CharacterMapper().map("Hi!!!Bye")) == [
        ("H", "soft", 0, "word_start", 1),
        ("i", "vowel", 0, "word_end", 1),
        ("!", "punctuation", -1, "standalone", 1),
        ("!", "punctuation", -1, "standalone", 2),
        ("!", "punctuation", -1, "standalone", 3),
        ("B", "muted", 1, "word_start", 1),
        ("y", "muted", 1, "middle", 1),
        ("e", "vowel", 1, "word_end", 1),
    ]


def test_numbers_are_regular_events() -> None:
    """Digits participate in word positions and repeat counts."""
    assert _shape(CharacterMapper().map("12 11")) == [
        ("1", "digit", 0, "word_start", 1),
        ("2", "digit", 0, "word_end", 1),
        (" ", "space", -1, "standalone", 1),
        ("1", "digit", 1, "word_start", 1),
        ("1", "digit", 1, "word_end", 2),
    ]


def test_empty_input_has_no_events() -> None:
    """Empty text still produces no sound events."""
    assert CharacterMapper().map("") == []


def test_custom_mapping_keeps_context_metadata() -> None:
    """Custom groups and overrides gain the same deterministic context."""
    accent = replace(DEFAULT_PROFILES["sharp"], name="accent")
    profiles = {**DEFAULT_PROFILES, "accent": accent}
    profile = MappingProfile(
        name="accented",
        groups=(CharacterGroup("accent", "qz"),) + DEFAULT_MAPPING.groups,
        overrides={"!": "accent"},
    )
    mapper = CharacterMapper(profile=profile, valid_profiles=profiles)

    assert _shape(mapper.map("Q! q")) == [
        ("Q", "accent", 0, "standalone", 1),
        ("!", "accent", -1, "standalone", 1),
        (" ", "space", -1, "standalone", 1),
        ("q", "accent", 1, "standalone", 1),
    ]


def test_three_argument_sound_event_construction() -> None:
    """Existing event construction keeps the documented defaults."""
    event = SoundEvent(0, "a", "vowel")

    assert event == SoundEvent(0, "a", "vowel", -1, "standalone", 1)
    assert (event.word_index, event.position, event.repeat_count) == (
        -1,
        "standalone",
        1,
    )
