"""Coqui XTTS v2: the built-in model, running inside the app itself."""

from __future__ import annotations

from voiceCloningStudio.models.voiceModels import EngineInfo, SetupStep

info = EngineInfo(
    engineId="xtts",
    displayName="XTTS v2",
    descriptionKey="engineXttsDescription",
    licenseKey="engineXttsLicense",
    external=False,
)


def steps() -> tuple[SetupStep, ...]:
    return ()
