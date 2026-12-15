"""Plain data for voice cloning: clips, profiles, requests, devices."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class AudioClip:
    """Mono audio as float32 samples in the range -1 to 1."""

    samples: np.ndarray
    sampleRate: int

    @property
    def durationSeconds(self) -> float:
        if self.sampleRate <= 0:
            return 0.0
        return len(self.samples) / self.sampleRate


@dataclass(frozen=True)
class VoiceProfile:
    """A named reference voice saved on disk."""

    profileId: str
    name: str
    audioPath: Path
    createdAt: str
    durationSeconds: float


@dataclass(frozen=True)
class SynthesisRequest:
    """Everything one Generate press needs."""

    text: str
    language: str
    referencePath: Path
    speed: float = 1.0


@dataclass(frozen=True)
class DeviceInfo:
    """Where the voice model runs, as torch names it, and how to say so."""

    kind: str  # "cuda" or "cpu"
    label: str

    @property
    def isGpu(self) -> bool:
        return self.kind == "cuda"
