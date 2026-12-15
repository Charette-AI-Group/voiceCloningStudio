"""OpenVoice V2 (MyShell) with MeloTTS voices: MIT licensed.

Both projects pin very old packages (transformers 4.27, librosa 0.9, torch<2),
so their code is installed on its own (no dependencies) from a fixed commit and
the packages the English and French parts really use are listed here instead.
"""

from __future__ import annotations

from voiceCloningStudio.models.voiceModels import EngineInfo, SetupStep
from voiceCloningStudio.services.voiceCloning.engines.commonSteps import (
    baseSteps,
    torchRequirements,
)

openVoiceCommit = "74a1d147b17a8c3092dd5430504bd83ef6c7eb23"
meloCommit = "209145371cff8fc3bd60d7be902ea69cbdb7965a"
sourcePackages = (
    "--no-deps",
    f"myshell-openvoice @ https://github.com/myshell-ai/OpenVoice/archive/{openVoiceCommit}.zip",
    f"melotts @ https://github.com/myshell-ai/MeloTTS/archive/{meloCommit}.zip",
)
neededPackages = (
    "numpy<2",
    "scipy",
    "librosa==0.10.2.post1",
    "soundfile",
    "pydub",
    "inflect==7.0.0",
    "unidecode",
    "eng_to_ipa",
    "txtsplit",
    "cached_path",
    "transformers==4.46.3",
    "num2words==0.5.12",
    "g2p_en==2.1.0",
    "anyascii",
    "gruut[fr]==2.2.3",
    "jieba",
    "cn2an",
    "pypinyin",
    "loguru",
    "tqdm",
    "nltk",
    "langid",
    "huggingface_hub",
)

info = EngineInfo(
    engineId="openvoice",
    displayName="OpenVoice V2",
    descriptionKey="engineOpenVoiceDescription",
    licenseKey="engineOpenVoiceLicense",
    installSizeGb=7.0,
)


def steps() -> tuple[SetupStep, ...]:
    return (
        *baseSteps(),
        SetupStep("setupStepPackages", "pip", (*torchRequirements(), *neededPackages)),
        SetupStep("setupStepPackages", "pip", sourcePackages),
        SetupStep("setupStepModel", "prefetch"),
    )
