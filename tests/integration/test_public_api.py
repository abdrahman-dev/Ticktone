"""Integration checks for the documented public API surface."""

import ticktone


def test_documented_top_level_exports_are_available() -> None:
    """The documented convenience imports exist at package level."""
    expected = {
        "AudioConfig",
        "CharacterGroup",
        "CharacterMapper",
        "Cozy",
        "DEFAULT_MAPPING",
        "DEFAULT_PROFILES",
        "MappingProfile",
        "Natural",
        "RetroHorror",
        "SciFi",
        "SoundEvent",
        "Ticktone",
        "TimingConfig",
    }
    assert expected <= set(ticktone.__all__)
    for name in expected:
        assert hasattr(ticktone, name)
