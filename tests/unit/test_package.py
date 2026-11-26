"""Smoke test for the foundation package."""

from importlib import import_module


def test_package_is_importable() -> None:
    """The installed package should be importable without audio hardware."""
    package = import_module("ticktone")
    assert package.__doc__ is not None
