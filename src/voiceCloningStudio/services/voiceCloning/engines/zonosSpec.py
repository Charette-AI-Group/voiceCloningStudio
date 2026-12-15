"""Zonos v0.1 transformer (Zyphra): Apache 2.0; phonemes from a private eSpeak NG copy."""

from __future__ import annotations

from voiceCloningStudio.models.voiceModels import EngineInfo, SetupStep
from voiceCloningStudio.services.voiceCloning.engines.commonSteps import (
    baseSteps,
    torchRequirements,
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
        SetupStep("setupStepPackages", "pip", (*torchRequirements(), "zonos==0.1.0.dev0")),
        SetupStep("setupStepEspeak", "download", (espeakUrl, espeakFile)),
        # Unpacked into engines/zonos/espeak; nothing is installed system-wide.
        SetupStep("setupStepEspeak", "extractMsi", (espeakFile, "espeak")),
        SetupStep("setupStepModel", "prefetch"),
    )
