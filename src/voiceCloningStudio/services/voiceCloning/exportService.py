"""Where exported generated speech goes, and the file name suggested for it."""

from __future__ import annotations

import os
from pathlib import Path

from voiceCloningStudio import appConfig
from voiceCloningStudio.models.voiceModels import GeneratedInfo
from voiceCloningStudio.services.voiceCloning.voiceFolderService import safeFolderName


def defaultExportPath(info: GeneratedInfo) -> Path:
    """A name not yet used in Generated Voices; recreates that folder if it was removed."""
    folder = appConfig.generatedVoicesDir
    folder.mkdir(parents=True, exist_ok=True)
    voice = safeFolderName(info.voiceName)
    model = safeFolderName(info.modelName)
    stamp = info.createdAt.strftime("%Y-%m-%d %H-%M")
    base = f"{voice} - {model} - {stamp}"
    used = {name.casefold() for name in os.listdir(folder)}

    number = 1
    while True:
        stem = base if number == 1 else f"{base} ({number})"
        # The user can switch to MP3 in the save dialog, so avoid both.
        if not any(f"{stem}{suffix}".casefold() in used for suffix in (".wav", ".mp3")):
            return folder / f"{stem}.wav"
        number += 1
