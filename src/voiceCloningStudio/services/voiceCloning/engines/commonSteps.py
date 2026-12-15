"""Setup steps several engines share: Python 3.12 and PyTorch 2.6 for CUDA 12.4.

Every extra engine uses the same PyTorch build, downloaded once (resumably)
and stored once in the shared uv cache, then linked into each environment.
"""

from __future__ import annotations

from voiceCloningStudio.models.voiceModels import SetupStep

pythonVersion = "3.12"
torchIndex = "https://download.pytorch.org/whl/cu124"
torchWheel = "torch-2.6.0+cu124-cp312-cp312-win_amd64.whl"
torchaudioWheel = "torchaudio-2.6.0+cu124-cp312-cp312-win_amd64.whl"


def wheelUrl(fileName: str) -> str:
    return f"{torchIndex}/{fileName.replace('+', '%2B')}"


def baseSteps() -> list[SetupStep]:
    """A fresh environment with PyTorch in it; the engine's own packages come next."""
    return [
        SetupStep("setupStepEnvironment", "venv", (pythonVersion,)),
        SetupStep("setupStepDownloadTorch", "download", (wheelUrl(torchWheel), torchWheel)),
        SetupStep(
            "setupStepDownloadTorch", "download", (wheelUrl(torchaudioWheel), torchaudioWheel)
        ),
    ]


def torchRequirements() -> tuple[str, ...]:
    """The downloaded wheels, for a pip step; {downloads} is the downloads folder."""
    return (f"{{downloads}}/{torchWheel}", f"{{downloads}}/{torchaudioWheel}")
