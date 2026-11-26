"""Unit tests for character mapping."""

from dataclasses import replace

import pytest

from ticktone.mapping import (
    DEFAULT_MAPPING,
    CharacterGroup,
    CharacterMapper,
    MappingProfile,
    map_text,
)
from ticktone.profiles import DEFAULT_PROFILES


def test_letters_are_case_insensitive() -> None:
    """Uppercase and lowercase letters map identically."""
    mapper = CharacterMapper()
    assert mapper.profile_for("T") == "sharp"
    assert mapper.profile_for("t") == "sharp"
    assert [event.profile for event in mapper.map("Aa")] == ["vowel", "vowel"]


def test_character_categories() -> None:
    """Each supported character category selects its intended profile."""
    mapper = CharacterMapper()
    assert mapper.profile_for("s") == "soft"
    assert mapper.profile_for("m") == "muted"
    assert mapper.profile_for(" ") == "space"
    assert mapper.profile_for("\n") == "space"
    assert mapper.profile_for(",") == "punctuation"
    assert mapper.profile_for("7") == "digit"
    assert mapper.profile_for("©") == "unknown"


def test_default_mapping_matches_existing_rules() -> None:
    """DEFAULT_MAPPING reproduces every built-in classification."""
    mapper = CharacterMapper()
    expected = {
        "t": "sharp",
        "k": "sharp",
        "p": "sharp",
        "c": "sharp",
        "q": "sharp",
        "x": "sharp",
        "s": "soft",
        "f": "soft",
        "h": "soft",
        "z": "soft",
        "v": "soft",
        "a": "vowel",
        "e": "vowel",
        "i": "vowel",
        "o": "vowel",
        "u": "vowel",
        "b": "muted",
        "d": "muted",
        "g": "muted",
        "m": "muted",
        "n": "muted",
        "l": "muted",
        "r": "muted",
        "w": "muted",
        "y": "muted",
        "j": "muted",
        " ": "space",
        "\t": "space",
        ",": "punctuation",
        "?": "punctuation",
        "7": "digit",
        "²": "digit",
        "©": "unknown",
        "—": "unknown",
        "é": "unknown",
    }
    for character, profile_name in expected.items():
        assert mapper.profile_for(character) == profile_name
    assert DEFAULT_MAPPING.name == "default"
    assert tuple(group.profile for group in DEFAULT_MAPPING.groups) == (
        "sharp",
        "soft",
        "vowel",
        "muted",
    )


def test_events_are_indexed_and_deterministic() -> None:
    """Repeated mapping produces identical indexed events."""
    mapper = CharacterMapper()
    first = mapper.map("Hi!")
    second = mapper.map("Hi!")
    assert first == second
    assert [event.index for event in first] == [0, 1, 2]
    assert [event.character for event in first] == ["H", "i", "!"]


def test_groups_are_evaluated_in_declared_order() -> None:
    """The first matching group wins."""
    first = MappingProfile(
        name="first",
        groups=(CharacterGroup("sharp", "x"), CharacterGroup("soft", "x")),
        overrides={},
    )
    second = MappingProfile(
        name="second",
        groups=(CharacterGroup("soft", "x"), CharacterGroup("sharp", "x")),
        overrides={},
    )
    assert CharacterMapper(profile=first).profile_for("X") == "sharp"
    assert CharacterMapper(profile=second).profile_for("x") == "soft"


def test_custom_group_replaces_default_classification() -> None:
    """A custom group can remap an existing character."""
    profile = MappingProfile(
        name="custom",
        groups=(CharacterGroup("soft", frozenset("m")),),
        overrides={},
    )
    mapper = CharacterMapper(profile=profile)
    assert mapper.profile_for("m") == "soft"
    assert mapper.profile_for("M") == "soft"


def test_overrides_apply_to_both_cases() -> None:
    """Character overrides extend the default mapping."""
    mapper = CharacterMapper({"x": "vowel"})
    assert mapper.profile_for("x") == "vowel"
    assert mapper.profile_for("X") == "vowel"


def test_override_case_is_symmetric() -> None:
    """An uppercase override key also covers the lowercase character."""
    mapper = CharacterMapper({"X": "vowel"})
    assert mapper.profile_for("X") == "vowel"
    assert mapper.profile_for("x") == "vowel"


def test_custom_profile_references() -> None:
    """Custom profiles can be selected by groups and overrides."""
    accent = replace(DEFAULT_PROFILES["sharp"], name="accent", tone_hz=410.0)
    profiles = {**DEFAULT_PROFILES, "accent": accent}
    profile = MappingProfile(
        name="accented",
        groups=(CharacterGroup("accent", "ß"),),
        overrides={"!": "accent"},
    )
    mapper = CharacterMapper(profile=profile, valid_profiles=profiles)

    assert mapper.profile_for("ß") == "accent"
    assert mapper.profile_for("!") == "accent"
    mapper.validate_profile_names(profiles)


def test_invalid_profile_names_are_rejected() -> None:
    """Mapping references are validated with useful errors."""
    with pytest.raises(ValueError, match="Unknown profile for mapping group"):
        CharacterMapper(
            profile=MappingProfile(
                name="bad-group",
                groups=(CharacterGroup("missing", "x"),),
                overrides={},
            )
        )
    with pytest.raises(ValueError, match="Unknown profile for mapping boundary"):
        CharacterMapper(
            profile=MappingProfile(
                name="bad-boundary",
                groups=(),
                overrides={},
                space_profile="missing",
            )
        )


def test_custom_boundary_profile_names() -> None:
    """Space and punctuation boundary names are configurable."""
    pause = replace(DEFAULT_PROFILES["space"], name="pause")
    break_profile = replace(DEFAULT_PROFILES["punctuation"], name="break")
    profiles = {**DEFAULT_PROFILES, "pause": pause, "break": break_profile}
    profile = MappingProfile(
        name="custom-boundaries",
        groups=DEFAULT_MAPPING.groups,
        overrides={},
        space_profile="pause",
        punctuation_profile="break",
    )
    mapper = CharacterMapper(profile=profile, valid_profiles=profiles)

    assert mapper.profile_for(" ") == "pause"
    assert mapper.profile_for("!") == "break"


def test_mapping_data_structures_are_immutable() -> None:
    """Mapping rules cannot be mutated after construction."""
    group = CharacterGroup("sharp", "x")
    profile = MappingProfile(name="fixed", groups=(group,), overrides={"x": "soft"})
    mapper = CharacterMapper(profile=profile)

    with pytest.raises(AttributeError):
        group.profile = "soft"  # type: ignore[misc]
    with pytest.raises(AttributeError):
        profile.name = "changed"  # type: ignore[misc]
    with pytest.raises(TypeError):
        mapper.profile.overrides["x"] = "sharp"


def test_invalid_overrides_are_rejected() -> None:
    """Invalid override keys and profile names fail explicitly."""
    with pytest.raises(ValueError, match="single characters"):
        CharacterMapper({"ab": "vowel"})
    with pytest.raises(ValueError, match="Unknown profile for override"):
        CharacterMapper({"a": "not-a-profile"})
    with pytest.raises(ValueError, match="Overrides must be a mapping"):
        CharacterMapper(["x"])  # type: ignore[arg-type]


def test_invalid_mapping_inputs_are_rejected() -> None:
    """Malformed groups and mapping profiles fail explicitly."""
    with pytest.raises(ValueError, match="single characters"):
        CharacterGroup("sharp", frozenset({"ab"}))
    with pytest.raises(ValueError, match="CharacterGroup instances"):
        MappingProfile(name="bad", groups=("sharp",), overrides={})  # type: ignore[list-item]
    with pytest.raises(ValueError, match="Character group entries"):
        CharacterGroup("sharp", frozenset({1}))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="Mapping overrides must be a mapping"):
        MappingProfile(name="bad", groups=(), overrides=[])  # type: ignore[arg-type]


def test_non_string_input_is_rejected() -> None:
    """Mapping requires text input."""
    with pytest.raises(TypeError, match="text must be a string"):
        CharacterMapper().map(123)  # type: ignore[arg-type]


def test_existing_map_text_and_mapper_signatures() -> None:
    """Legacy mapping calls keep working."""
    assert [event.profile for event in CharacterMapper().map("ab")] == [
        "vowel",
        "muted",
    ]
    assert CharacterMapper({"x": "vowel"}).profile_for("X") == "vowel"
    assert [event.profile for event in map_text("abc", {"s": "soft"})] == [
        "vowel",
        "muted",
        "sharp",
    ]
