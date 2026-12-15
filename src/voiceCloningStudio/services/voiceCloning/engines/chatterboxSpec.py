"""Chatterbox Multilingual (Resemble AI): MIT licence, 23 languages."""

from __future__ import annotations

from voiceCloningStudio.models.voiceModels import EngineInfo, SetupStep
from voiceCloningStudio.services.voiceCloning.engines.commonSteps import (
    baseSteps,
    torchRequirements,
)

info = EngineInfo(
    engineId="chatterbox",
    displayName="Chatterbox Multilingual",
    descriptionKey="engineChatterboxDescription",
    licenseKey="engineChatterboxLicense",
    # Chatterbox has no speed setting; it paces itself from the reference voice.
    supportsSpeed=False,
    installSizeGb=9.0,
)


def steps() -> tuple[SetupStep, ...]:
    return (
        *baseSteps(),
        SetupStep(
            "setupStepPackages",
            "pip",
            (*torchRequirements(), "chatterbox-tts==0.1.7", "setuptools<81"),
        ),
        SetupStep("setupStepModel", "prefetch"),
    )
