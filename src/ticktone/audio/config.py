"""Audio output configuration."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class AudioConfig:
    """Sample rate, gain, safety ceiling, and deterministic noise seed."""

    sample_rate: int = 44_100
    amplitude: float = 0.42
    peak_limit: float = 0.90
    seed: int = 0

    def __post_init__(self) -> None:
        """Validate audio values explicitly."""
        if self.sample_rate <= 0:
            raise ValueError("Sample rate must be positive.")
        if not 0.0 < self.amplitude <= 1.0:
            raise ValueError("Amplitude must be between 0 and 1.")
        if not 0.0 < self.peak_limit <= 1.0:
            raise ValueError("Peak limit must be between 0 and 1.")
        if self.seed < 0:
            raise ValueError("Seed must be non-negative.")


__all__ = ["AudioConfig"]
