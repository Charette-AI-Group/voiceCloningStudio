"""The voice models the Generate tab offers, where each lives, and which is chosen."""

from __future__ import annotations

import shutil
from pathlib import Path
from types import ModuleType

from voiceCloningStudio import appConfig
from voiceCloningStudio.models.voiceModels import EngineInfo, SetupStep
from voiceCloningStudio.services import settingsService
from voiceCloningStudio.services.voiceCloning.engines import (
    chatterboxSpec,
    commonSteps,
    f5ttsSpec,
    openvoiceSpec,
    xttsSpec,
    zonosSpec,
)

engineKey = "generate/engine"
defaultEngineId = xttsSpec.info.engineId
specs: tuple[ModuleType, ...] = (xttsSpec, chatterboxSpec, f5ttsSpec, zonosSpec, openvoiceSpec)
catalog: tuple[EngineInfo, ...] = tuple(spec.info for spec in specs)


def findEngine(engineId: str) -> EngineInfo:
    for info in catalog:
        if info.engineId == engineId:
            return info
    raise KeyError(engineId)


def setupSteps(engineId: str) -> tuple[SetupStep, ...]:
    for spec in specs:
        if spec.info.engineId == engineId:
            return spec.steps()
    raise KeyError(engineId)


def engineDir(engineId: str) -> Path:
    return appConfig.enginesDir / engineId


def venvDir(engineId: str) -> Path:
    return engineDir(engineId) / ".venv"


def venvPython(engineId: str) -> Path:
    return venvDir(engineId) / "Scripts" / "python.exe"


def workerScript(engineId: str) -> Path:
    return engineDir(engineId) / "worker.py"


def syncWorkerScripts(engineId: str) -> None:
    """Copy bundled worker scripts into enginesDir when running from a frozen build."""
    sourceRoot = appConfig.bundledEnginesDir
    if not sourceRoot.is_dir() or sourceRoot.resolve() == appConfig.enginesDir.resolve():
        return
    pairs = [
        (sourceRoot / "common" / "workerProtocol.py",
         appConfig.enginesDir / "common" / "workerProtocol.py"),
        (sourceRoot / engineId / "worker.py", workerScript(engineId)),
    ]
    for source, target in pairs:
        if not source.is_file():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.is_file() or target.read_bytes() != source.read_bytes():
            shutil.copy2(source, target)


def installedMarker(engineId: str) -> Path:
    """Written by the last setup step, so a half-finished install never counts."""
    return engineDir(engineId) / ".installed"


def isInstalled(engineId: str) -> bool:
    if engineId == "xttsGpu":
        return installedMarker(engineId).is_file() and venvPython(engineId).is_file()
    if not findEngine(engineId).external:
        return True
    return installedMarker(engineId).is_file() and venvPython(engineId).is_file()


def loadSelectedEngine() -> str:
    value = settingsService.openSettings().value(engineKey, defaultEngineId)
    if isinstance(value, str) and value in {info.engineId for info in catalog}:
        return value
    return defaultEngineId


def saveSelectedEngine(engineId: str) -> None:
    settingsService.writeValue(engineKey, engineId)


def estimatedInstallSizeGb(engineId: str, useGpu: bool | None = None) -> float:
    """Approximate install size, smaller on CPU-only PCs where PyTorch is ~210 MB."""
    info = findEngine(engineId)
    if not info.external or info.installSizeGb <= 0:
        return info.installSizeGb
    gpu = commonSteps.shouldUseGpuTorch() if useGpu is None else useGpu
    if gpu:
        return info.installSizeGb
    return round(max(info.installSizeGb - commonSteps.cpuSizeReductionGb, 0.5), 1)
