"""Plain data for voice cloning: clips, profiles, requests, devices, microphones."""

from __future__ import annotations

import datetime
from dataclasses import dataclass, field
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


@dataclass(frozen=True, eq=False)
class ClipSaveState:
    """Progress of saving one clip under Saved Voices."""

    clip: AudioClip
    isSaving: bool
    isSaved: bool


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
    # Which voice model speaks it (engineCatalog); XTTS v2 unless chosen otherwise.
    engineId: str = "xtts"
    # Renames of saved voices after the request was made are followed by synthesis.
    referenceMark: int | None = field(default=None, compare=False, repr=False)


@dataclass(frozen=True)
class GeneratedInfo:
    """What produced a result, kept even if the user later chooses another voice or model."""

    voiceName: str
    modelName: str
    createdAt: datetime.datetime


@dataclass(frozen=True)
class DeviceInfo:
    """Where the voice model runs, as torch names it, and how to say so."""

    kind: str  # "cuda" or "cpu"
    # The graphics card's name, or a short note for a CPU; shown inside a
    # translated phrase by deviceService.describeDevice.
    label: str = ""
    # Why a CPU is used despite a card: "", "noTorch" or "unsupported".
    reason: str = ""
    # CUDA device index (0, 1, ...) when kind == "cuda".
    index: int = 0
    # True when XTTS v2 runs in the separate CUDA worker venv (frozen CPU-only app).
    useGpuWorker: bool = False

    @property
    def isGpu(self) -> bool:
        return self.kind == "cuda"

    @property
    def torchDevice(self) -> str:
        """Device string for PyTorch: 'cpu', 'cuda:0', 'cuda:1', ..."""
        return f"cuda:{self.index}" if self.isGpu else "cpu"

    @property
    def deviceId(self) -> str:
        """Stable key saved in settings.ini and combo box item data."""
        return self.torchDevice


@dataclass(frozen=True)
class HardwareGpu:
    """An NVIDIA graphics card found outside PyTorch (for example via nvidia-smi)."""

    index: int
    name: str
    driverVersion: str = ""


@dataclass(frozen=True)
class DeviceInventory:
    """All cloning devices available right now, plus whether GPU support can be downloaded."""

    # Always starts with CPU, followed by each usable GPU.
    devices: tuple[DeviceInfo, ...] = (DeviceInfo("cpu"),)
    # True when torch is CPU-only, GPU support is not installed, and a compatible GPU was found.
    gpuSupportNeeded: bool = False
    detectedGpuNames: tuple[str, ...] = ()
    gpuSupportSizeGb: float = 2.7



@dataclass(frozen=True)
class MicrophoneInfo:
    """One input device, as PortAudio lists it right now."""

    name: str
    # PortAudio's device number; only valid until the next rescan.
    index: int
    hostApi: str
    isDefault: bool = False


@dataclass(frozen=True)
class MicrophoneList:
    """The microphones found by one scan, each listed once."""

    microphones: tuple[MicrophoneInfo, ...] = ()

    @property
    def defaultMicrophone(self) -> MicrophoneInfo | None:
        return next((mic for mic in self.microphones if mic.isDefault), None)

    def find(self, name: str) -> MicrophoneInfo | None:
        return next((mic for mic in self.microphones if mic.name == name), None)


@dataclass(frozen=True)
class EngineInfo:
    """A voice model the Generate tab can use."""

    engineId: str
    # A product name, the same in every language.
    displayName: str
    descriptionKey: str
    licenseKey: str
    supportsSpeed: bool = True
    languages: tuple[str, ...] = ("en", "fr")
    # Runs in its own environment under engines/, installed from the app.
    external: bool = True
    # Disk space the install takes (packages and model files), for the question.
    installSizeGb: float = 0.0


@dataclass(frozen=True)
class SetupStep:
    """One step of installing an engine; see engineSetup for the kinds."""

    labelKey: str
    kind: str
    arguments: tuple[str, ...] = ()
