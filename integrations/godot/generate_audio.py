"""Offline WAV generation tool for Godot asset workflows.

This script uses Ticktone's public Python API. The generated WAV is a normal
asset that Godot imports; no Python code is used by the shipped game.
"""

from __future__ import annotations

import argparse
import math
from collections.abc import Sequence
from pathlib import Path

from ticktone import AudioConfig, Ticktone
from ticktone.modes import Natural
from ticktone.themes import Cozy, RetroHorror, SciFi

_THEMES = ("natural", "retro_horror", "cozy", "scifi")


def _speed(value: str) -> float:
    """Parse and validate a generation speed."""
    try:
        number = float(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("speed must be a number") from error
    if not math.isfinite(number) or not 0.5 <= number <= 2.0:
        raise argparse.ArgumentTypeError("speed must be between 0.5 and 2.0")
    return number


def _seed(value: str) -> int:
    """Parse and validate a deterministic noise seed."""
    try:
        number = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("seed must be an integer") from error
    if number < 0:
        raise argparse.ArgumentTypeError("seed must be non-negative")
    return number


def _build_parser() -> argparse.ArgumentParser:
    """Return the command-line parser."""
    parser = argparse.ArgumentParser(
        description="Generate a WAV asset for a Godot project from text."
    )
    parser.add_argument("--text", required=True, help="Text to convert to audio.")
    parser.add_argument(
        "--output",
        required=True,
        type=Path,
        help="Destination .wav path; parent directories are created.",
    )
    parser.add_argument(
        "--theme",
        required=True,
        choices=_THEMES,
        help="Sound identity to use.",
    )
    parser.add_argument(
        "--speed",
        type=_speed,
        default=1.0,
        help="Generation speed from 0.5 to 2.0 (default: 1.0).",
    )
    parser.add_argument(
        "--seed",
        type=_seed,
        default=0,
        help="Non-negative deterministic noise seed (default: 0).",
    )
    return parser


def _build_engine(theme: str, seed: int) -> Ticktone:
    """Build an engine using only public Ticktone constructors."""
    audio = AudioConfig(seed=seed)
    if theme == "natural":
        return Ticktone(mode=Natural(), audio=audio)
    if theme == "retro_horror":
        return Ticktone(theme=RetroHorror(), audio=audio)
    if theme == "cozy":
        return Ticktone(theme=Cozy(), audio=audio)
    if theme == "scifi":
        return Ticktone(theme=SciFi(), audio=audio)
    raise ValueError(f"Unknown sound identity: {theme!r}.")


def main(argv: Sequence[str] | None = None) -> int:
    """Generate one WAV asset and return a process exit code."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.output.suffix.lower() != ".wav":
        parser.error("--output must point to a .wav file")

    try:
        engine = _build_engine(args.theme, args.seed)
        audio = engine.generate(args.text, speed=args.speed)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        path = engine.export(audio, args.output)
    except (ValueError, OSError) as error:
        parser.error(str(error))

    print(
        f"Wrote {args.theme} WAV to {path} "
        f"({audio.duration_seconds:.3f}s, {path.stat().st_size} bytes)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
