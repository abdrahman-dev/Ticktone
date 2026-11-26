"""In-memory audio buffer type."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True, slots=True)
class AudioBuffer:
    """Mono floating-point audio samples and their sample rate."""

    samples: np.ndarray
    sample_rate: int

    def __post_init__(self) -> None:
        """Validate buffer shape and sample rate."""
        if self.samples.ndim != 1:
            raise ValueError("Audio samples must be a one-dimensional array.")
        if self.sample_rate <= 0:
            raise ValueError("Sample rate must be positive.")

    @property
    def duration_seconds(self) -> float:
        """Return the buffer duration in seconds."""
        return self.samples.size / self.sample_rate

    @property
    def peak(self) -> float:
        """Return the maximum absolute sample value."""
        if self.samples.size == 0:
            return 0.0
        return float(np.max(np.abs(self.samples)))

    def to_metadata(self) -> dict[str, int | float]:
        """Return JSON-compatible metadata for future adapters."""
        return {
            "sample_rate": self.sample_rate,
            "frame_count": int(self.samples.size),
            "duration_seconds": self.duration_seconds,
            "peak": self.peak,
        }


__all__ = ["AudioBuffer"]
