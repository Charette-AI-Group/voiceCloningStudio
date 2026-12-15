"""Zonos v0.1 transformer (Zyphra): Apache 2.0; phonemes from a private eSpeak NG copy."""

from __future__ import annotations

from voiceCloningStudio.models.voiceModels import EngineInfo, SetupStep
from voiceCloningStudio.services.voiceCloning.engines.commonSteps import (
    baseSteps,
    torchRequirements,
)

# Zyphra's code from a fixed commit, unpacked next to the worker. (The "zonos"
# name on PyPI belongs to an unrelated, empty package.)
zonosCommit = "bc40d98e1e1ab54fc65c483be127a90e3c7c0645"
zonosUrl = f"https://github.com/Zyphra/Zonos/archive/{zonosCommit}.zip"
zonosFile = f"zonos-{zonosCommit[:8]}.zip"
# Zonos's own requirements, without the web demo (gradio).
zonosPackages = (
    "setuptools",
    "packaging",
    "inflect>=7.5.0",
    "kanjize>=1.5.0",
    "numpy>=2.2.2",
    "phonemizer>=3.3.0",
    "sudachidict-full>=20241021",
    "sudachipy>=0.6.10",
    "transformers>=4.48.1",
    "soundfile>=0.13.1",
    "huggingface-hub>=0.28.1",
)
espeakUrl = "https://github.com/espeak-ng/espeak-ng/releases/download/1.52.0/espeak-ng.msi"
espeakFile = "espeak-ng-1.52.0.msi"

info = EngineInfo(
    engineId="zonos",
    displayName="Zonos",
    descriptionKey="engineZonosDescription",
    licenseKey="engineZonosLicense",
    installSizeGb=10.0,
)


def steps() -> tuple[SetupStep, ...]:
    return (
        *baseSteps(),
        SetupStep("setupStepPackages", "pip", (*torchRequirements(), *zonosPackages)),
        SetupStep("setupStepPackages", "download", (zonosUrl, zonosFile)),
        SetupStep("setupStepPackages", "extractZip", (zonosFile, "source")),
        SetupStep("setupStepEspeak", "download", (espeakUrl, espeakFile)),
        # Unpacked into engines/zonos/espeak; nothing is installed system-wide.
        SetupStep("setupStepEspeak", "extractMsi", (espeakFile, "espeak")),
        SetupStep("setupStepModel", "prefetch"),
    )
