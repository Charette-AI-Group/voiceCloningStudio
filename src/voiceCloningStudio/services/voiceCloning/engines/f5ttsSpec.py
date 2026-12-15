"""F5-TTS: MIT code, CC BY-NC 4.0 models; English model plus a French fine-tune."""

from __future__ import annotations

from voiceCloningStudio.models.voiceModels import EngineInfo, SetupStep
from voiceCloningStudio.services.voiceCloning.engines.commonSteps import (
    baseSteps,
    torchRequirements,
)

info = EngineInfo(
    engineId="f5tts",
    displayName="F5-TTS",
    descriptionKey="engineF5Description",
    licenseKey="engineF5License",
    installSizeGb=11.0,
)


def steps() -> tuple[SetupStep, ...]:
    return (
        *baseSteps(),
        SetupStep("setupStepPackages", "pip", (*torchRequirements(), "f5-tts==1.2.0")),
        SetupStep("setupStepModel", "prefetch"),
    )
