"""Integration tests for the offline Godot WAV generation CLI."""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
import pytest

_ROOT = Path(__file__).resolve().parents[2]
_SCRIPT = _ROOT / "integrations" / "godot" / "generate_audio.py"
_THEMES = ("natural", "retro_horror", "cozy", "scifi")
_DEFAULT_FINGERPRINT = (
    "320aa93f38d3be1062b900cb154480fff5646433e3346fa94901b2af6592aa38"
)


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    """Run the real CLI from the repository root."""
    env = os.environ.copy()
    source_path = str(_ROOT / "src")
    inherited = env.get("PYTHONPATH")
    env["PYTHONPATH"] = (
        os.pathsep.join((source_path, inherited)) if inherited else source_path
    )
    return subprocess.run(
        [sys.executable, str(_SCRIPT), *args],
        cwd=_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize("theme", _THEMES)
def test_cli_generates_valid_wav_in_nested_directory(
    tmp_path: Path, theme: str
) -> None:
    """Every identity writes a valid WAV and creates missing parents."""
    output = tmp_path / "nested" / "deep" / f"{theme}.wav"
    result = _run(
        "--text",
        "Hello World",
        "--theme",
        theme,
        "--speed",
        "1.0",
        "--seed",
        "3",
        "--output",
        str(output),
    )

    assert result.returncode == 0, result.stderr
    assert output.parent.is_dir()

    with wave.open(str(output), "rb") as wav:
        assert wav.getnchannels() == 1
        assert wav.getsampwidth() == 2
        assert wav.getframerate() == 44_100
        frames = wav.getnframes()
        data = wav.readframes(frames)

    assert frames > 0
    samples = np.frombuffer(data, dtype="<i2").astype(np.float64) / 32_768.0
    assert np.all(np.isfinite(samples))
    assert int(np.count_nonzero(np.abs(samples) >= 1.0)) == 0


def test_cli_is_deterministic_for_same_seed(tmp_path: Path) -> None:
    """The same seed and text produce byte-identical WAV files."""
    outputs = []
    for name in ("first.wav", "second.wav"):
        output = tmp_path / name
        result = _run(
            "--text",
            "Take Me Home",
            "--theme",
            "scifi",
            "--seed",
            "11",
            "--output",
            str(output),
        )
        assert result.returncode == 0, result.stderr
        outputs.append(output.read_bytes())

    assert outputs[0] == outputs[1]


def test_cli_natural_matches_default_fingerprint(tmp_path: Path) -> None:
    """The Natural CLI path preserves the established default output."""
    output = tmp_path / "hello.wav"
    result = _run(
        "--text",
        "Hello World",
        "--theme",
        "natural",
        "--output",
        str(output),
    )

    assert result.returncode == 0, result.stderr
    with wave.open(str(output), "rb") as wav:
        data = wav.readframes(wav.getnframes())

    assert hashlib.sha256(data).hexdigest() == _DEFAULT_FINGERPRINT


def test_cli_rejects_unknown_theme(tmp_path: Path) -> None:
    """Unknown identities fail with a parser error, not a traceback."""
    result = _run(
        "--text",
        "Hello World",
        "--theme",
        "unknown",
        "--output",
        str(tmp_path / "out.wav"),
    )

    assert result.returncode != 0
    assert "invalid choice" in result.stderr
    assert "Traceback" not in result.stderr


def test_cli_rejects_invalid_speed(tmp_path: Path) -> None:
    """Speeds outside the supported range fail cleanly."""
    result = _run(
        "--text",
        "Hello World",
        "--theme",
        "cozy",
        "--speed",
        "3.0",
        "--output",
        str(tmp_path / "out.wav"),
    )

    assert result.returncode != 0
    assert "speed must be between 0.5 and 2.0" in result.stderr
    assert "Traceback" not in result.stderr
