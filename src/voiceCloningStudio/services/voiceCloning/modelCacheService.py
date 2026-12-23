"""Point every voice model at the Models folder in Documents, using copies.

Hugging Face libraries read HF_HOME and HF_HUB_CACHE when they are imported,
so useModelCache() must run before torch, TTS, or huggingface_hub is imported:
at the start of the app, and at the start of every engine worker.

On Windows without Developer Mode, creating the symlinks of the Hugging Face
cache fails with WinError 1314. huggingface_hub 0.36 (used by the app and by
OpenVoice) can then raise that error instead of copying, when files are
downloaded in parallel. HF_HUB_DISABLE_SYMLINKS=1 makes copies in newer
versions; older versions are told directly that symlinks are not supported.
"""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

from voiceCloningStudio import appConfig

logger = logging.getLogger(__name__)


def useModelCache() -> Path:
    """Send the Hugging Face cache to the Models folder; returns that folder."""
    models = str(appConfig.modelsDir)
    os.environ["HF_HOME"] = models
    os.environ["HF_HUB_CACHE"] = models
    os.environ["HUGGINGFACE_HUB_CACHE"] = models
    os.environ["HF_HUB_DISABLE_SYMLINKS"] = "1"
    os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
    useCopiesIfLoaded()
    return appConfig.modelsDir


def useCopiesIfLoaded() -> None:
    """For huggingface_hub 0.36, which has no HF_HUB_DISABLE_SYMLINKS setting."""
    hub = sys.modules.get("huggingface_hub")
    if hub is None:
        return
    constants = getattr(hub, "constants", None)
    if constants is not None:
        constants.HF_HUB_CACHE = str(appConfig.modelsDir)
    fileDownload = sys.modules.get("huggingface_hub.file_download")
    if fileDownload is not None and not hasattr(constants, "HF_HUB_DISABLE_SYMLINKS"):
        fileDownload.are_symlinks_supported = lambda cache_dir=None: False


def workerEnvironment(environment: dict[str, str]) -> dict[str, str]:
    """The environment of an engine worker or its setup, with the same cache."""
    models = str(appConfig.modelsDir)
    environment = dict(environment)
    environment.update({
        "HF_HOME": models,
        "HF_HUB_CACHE": models,
        "HUGGINGFACE_HUB_CACHE": models,
        "HF_HUB_DISABLE_SYMLINKS": "1",
        "HF_HUB_DISABLE_SYMLINKS_WARNING": "1",
    })
    return environment
