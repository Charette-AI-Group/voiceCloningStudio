"""Setup steps several engines share: Python 3.12 and PyTorch 2.6 (CPU or CUDA 12.4).

Every extra engine uses the same PyTorch build, downloaded once and stored once
in the shared downloads folder and uv cache, then hardlinked into each venv.
PCs without GPU support get the small CPU build (~209 MB); once GPU support is
installed (or when running from source with CUDA), engines get the CUDA 12.4
build (~2.54 GB) automatically.
"""

from __future__ import annotations

import sys

from voiceCloningStudio import appConfig
from voiceCloningStudio.models.voiceModels import SetupStep

pythonVersion = "3.12"
gpuIndex = "https://download.pytorch.org/whl/cu124"
cpuIndex = "https://download.pytorch.org/whl/cpu"

# Measured on download.pytorch.org:
# cu124: torch 2,532,302,369 B + torchaudio 4,157,942 B (~2.54 GB)
# cpu:   torch   206,493,444 B + torchaudio 2,438,883 B (~209 MB)
gpuTorchWheel = "torch-2.6.0+cu124-cp312-cp312-win_amd64.whl"
gpuTorchaudioWheel = "torchaudio-2.6.0+cu124-cp312-cp312-win_amd64.whl"
cpuTorchWheel = "torch-2.6.0+cpu-cp312-cp312-win_amd64.whl"
cpuTorchaudioWheel = "torchaudio-2.6.0+cpu-cp312-cp312-win_amd64.whl"

# Backwards-compatible aliases for callers that reference the GPU wheel names.
torchIndex = gpuIndex
torchWheel = gpuTorchWheel
torchaudioWheel = gpuTorchaudioWheel
cpuSizeReductionGb = 2.3


def shouldUseGpuTorch() -> bool:
    """True when extra engines should install CUDA PyTorch instead of the small CPU build."""
    gpuMarker = appConfig.enginesDir / "xttsGpu" / ".installed"
    gpuPython = appConfig.enginesDir / "xttsGpu" / ".venv" / "Scripts" / "python.exe"
    if gpuMarker.is_file() and gpuPython.is_file():
        return True
    torchModule = sys.modules.get("torch")
    if torchModule is not None:
        return bool(torchModule.cuda.is_available())
    try:
        import torch
    except ImportError:
        return False
    return bool(torch.cuda.is_available())


def wheelUrl(fileName: str, *, useGpu: bool = True) -> str:
    index = gpuIndex if useGpu else cpuIndex
    return f"{index}/{fileName.replace('+', '%2B')}"


def wheelNames(useGpu: bool | None = None) -> tuple[str, str]:
    gpu = shouldUseGpuTorch() if useGpu is None else useGpu
    if gpu:
        return gpuTorchWheel, gpuTorchaudioWheel
    return cpuTorchWheel, cpuTorchaudioWheel


def baseSteps(useGpu: bool | None = None) -> list[SetupStep]:
    """A fresh environment with PyTorch in it; the engine's own packages come next."""
    gpu = shouldUseGpuTorch() if useGpu is None else useGpu
    torchName, audioName = wheelNames(gpu)
    stepKey = "setupStepDownloadTorch" if gpu else "setupStepDownloadTorchCpu"
    return [
        SetupStep("setupStepEnvironment", "venv", (pythonVersion,)),
        SetupStep(stepKey, "download", (wheelUrl(torchName, useGpu=gpu), torchName)),
        SetupStep(stepKey, "download", (wheelUrl(audioName, useGpu=gpu), audioName)),
    ]


def torchRequirements(useGpu: bool | None = None) -> tuple[str, ...]:
    """The downloaded wheels, for a pip step; {downloads} is the downloads folder."""
    torchName, audioName = wheelNames(useGpu)
    return (f"{{downloads}}/{torchName}", f"{{downloads}}/{audioName}")
