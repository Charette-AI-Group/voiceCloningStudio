"""Detecting NVIDIA GPUs outside PyTorch and installing the CUDA worker for XTTS v2.

The standalone Windows release bundles CPU-only PyTorch so the download stays
small and works on any PC. When a PC has a compatible NVIDIA graphics card,
this service installs a separate Python 3.12 environment with CUDA 12.4 PyTorch
under engines/xttsGpu/ using the bundled uv.exe, sharing the wheel downloads
and uv cache with the extra voice models.
"""

from __future__ import annotations

import json
import logging
import shutil
import subprocess
import time
from collections.abc import Callable
from pathlib import Path

from voiceCloningStudio import appConfig
from voiceCloningStudio.models.voiceModels import DeviceInfo, HardwareGpu, SetupStep
from voiceCloningStudio.services.voiceCloning.engines import commonSteps, engineCatalog
from voiceCloningStudio.services.voiceCloning.engines.engineSetup import (
    Runner,
    SetupCallbacks,
    SetupCancelled,
)

logger = logging.getLogger(__name__)

gpuSupportEngineId = "xttsGpu"
# Measured wheel sizes on download.pytorch.org/whl/cu124:
# torch-2.6.0+cu124 (2.53 GB) + torchaudio-2.6.0+cu124 (4 MB) + Python 3.12 & XTTS packages.
gpuSupportSizeGb = 2.7
# CUDA 12.4 requires NVIDIA Windows driver 551.61 or newer.
minCuda124Driver = (551, 61)
probeTimeoutSeconds = 20

CommandRunner = Callable[[list[str], int], subprocess.CompletedProcess[str]]

workerProbeCode = (
    "import json, torch; "
    "avail = torch.cuda.is_available(); "
    "archs = list(torch.cuda.get_arch_list()) if avail else []; "
    "gpus = ["
    "{'index': i, 'name': torch.cuda.get_device_name(i), "
    "'capability': list(torch.cuda.get_device_capability(i))} "
    "for i in range(torch.cuda.device_count())] if avail else []; "
    "print(json.dumps({'archs': archs, 'gpus': gpus}))"
)


def runSubprocess(command: list[str], timeout: int) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def gpuSupportDir() -> Path:
    return appConfig.enginesDir / gpuSupportEngineId


def venvPython() -> Path:
    return gpuSupportDir() / ".venv" / "Scripts" / "python.exe"


def installedMarker() -> Path:
    return gpuSupportDir() / ".installed"


def isInstalled() -> bool:
    return installedMarker().is_file() and venvPython().is_file()


def setupSteps() -> tuple[SetupStep, ...]:
    """Python 3.12 + CUDA 12.4 PyTorch (shared wheels) + Coqui XTTS v2 packages."""
    return (
        *commonSteps.baseSteps(useGpu=True),
        SetupStep(
            "setupStepPackages",
            "pip",
            (
                *commonSteps.torchRequirements(useGpu=True),
                "coqui-tts>=0.28,<0.29",
                "transformers>=4.57,<5",
                "six>=1.16",
                "numpy>=1.26",
                "soundfile>=0.12",
            ),
        ),
    )


def installedExtraEngines() -> tuple[str, ...]:
    """Extra voice models already installed on disk that can be upgraded to CUDA PyTorch."""
    return tuple(
        info.engineId
        for info in engineCatalog.catalog
        if info.external and engineCatalog.isInstalled(info.engineId)
    )


def installGpuSupport(
    callbacks: SetupCallbacks,
    runner: Runner | None = None,
    upgradeRunnerFactory: Callable[[str, SetupCallbacks], Runner] = Runner,
) -> None:
    """Download CUDA PyTorch once, set up engines/xttsGpu, and upgrade installed extra models."""
    engineCatalog.syncWorkerScripts(gpuSupportEngineId)
    steps = setupSteps()
    extras = installedExtraEngines()
    totalSteps = len(steps) + len(extras)
    run = runner or Runner(gpuSupportEngineId, callbacks)
    marker = installedMarker()
    marker.unlink(missing_ok=True)
    for index, step in enumerate(steps, start=1):
        if callbacks.isCancelled():
            raise SetupCancelled()
        callbacks.onStep(index, totalSteps, step.labelKey)
        run.runStep(step)
    gpuRequirements = commonSteps.torchRequirements(useGpu=True)
    for offset, extraId in enumerate(extras, start=1):
        if callbacks.isCancelled():
            raise SetupCancelled()
        callbacks.onStep(len(steps) + offset, totalSteps, "setupStepUpgradeEngine")
        upgradeRunnerFactory(extraId, callbacks).pipInstall(gpuRequirements)
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text(time.strftime("%Y-%m-%d %H:%M:%S"), encoding="utf-8")


def parseDriverVersion(text: str) -> tuple[int, int] | None:
    parts = [part.strip() for part in text.strip().split(".") if part.strip()]
    if len(parts) < 2:
        return None
    try:
        return int(parts[0]), int(parts[1])
    except ValueError:
        return None


def isDriverCompatible(driverVersion: str) -> bool:
    parsed = parseDriverVersion(driverVersion)
    return parsed is not None and parsed >= minCuda124Driver


def findNvidiaSmi() -> str | None:
    found = shutil.which("nvidia-smi")
    if found:
        return found
    for candidate in (
        Path(r"C:\Windows\System32\nvidia-smi.exe"),
        Path(r"C:\Program Files\NVIDIA Corporation\NVSMI\nvidia-smi.exe"),
    ):
        if candidate.is_file():
            return str(candidate)
    return None


def parseNvidiaSmiOutput(stdout: str) -> tuple[HardwareGpu, ...]:
    gpus: list[HardwareGpu] = []
    for rawLine in stdout.splitlines():
        line = rawLine.strip()
        if not line:
            continue
        parts = [part.strip() for part in line.split(",")]
        if len(parts) < 3:
            continue
        try:
            index = int(parts[0])
        except ValueError:
            continue
        name = parts[1]
        driver = parts[2]
        if name:
            gpus.append(HardwareGpu(index=index, name=name, driverVersion=driver))
    return tuple(gpus)


def detectHardwareNvidiaGpus(
    commandRunner: CommandRunner | None = None,
    smiFinder: Callable[[], str | None] | None = None,
) -> tuple[HardwareGpu, ...]:
    """Find NVIDIA GPUs whose driver is new enough for CUDA 12.4, without torch."""
    runner = commandRunner or runSubprocess
    smi = (smiFinder or findNvidiaSmi)()
    if smi is None:
        return ()
    command = [
        smi,
        "--query-gpu=index,name,driver_version",
        "--format=csv,noheader",
    ]
    try:
        result = runner(command, probeTimeoutSeconds)
    except (OSError, subprocess.SubprocessError) as error:
        logger.info("nvidia-smi check failed: %s", error)
        return ()
    if result.returncode != 0:
        logger.info("nvidia-smi returned %s", result.returncode)
        return ()
    compatible: list[HardwareGpu] = []
    for gpu in parseNvidiaSmiOutput(result.stdout):
        if isDriverCompatible(gpu.driverVersion):
            compatible.append(gpu)
        else:
            logger.info(
                "Skipping %s: driver %s is older than %s.%s",
                gpu.name,
                gpu.driverVersion,
                minCuda124Driver[0],
                minCuda124Driver[1],
            )
    return tuple(compatible)


def detectWorkerGpus(
    commandRunner: CommandRunner | None = None,
) -> tuple[DeviceInfo, ...]:
    """Ask the installed xttsGpu venv which CUDA GPUs its PyTorch can drive."""
    if not isInstalled():
        return ()
    runner = commandRunner or runSubprocess
    try:
        result = runner([str(venvPython()), "-c", workerProbeCode], probeTimeoutSeconds)
    except (OSError, subprocess.SubprocessError) as error:
        logger.warning("GPU worker probe failed: %s", error)
        return ()
    if result.returncode != 0 or not result.stdout.strip():
        return ()
    try:
        payload = json.loads(result.stdout.strip().splitlines()[-1])
    except json.JSONDecodeError:
        return ()
    archs = set(payload.get("archs") or [])
    devices: list[DeviceInfo] = []
    for entry in payload.get("gpus") or []:
        name = str(entry.get("name", "")).strip()
        index = int(entry.get("index", 0))
        cap = entry.get("capability") or [0, 0]
        arch = f"sm_{cap[0]}{cap[1]}"
        if archs and arch not in archs:
            logger.warning("%s (%s) is not supported by the GPU worker PyTorch", name, arch)
            continue
        if name:
            devices.append(DeviceInfo("cuda", name, index=index, useGpuWorker=True))
    return tuple(devices)
