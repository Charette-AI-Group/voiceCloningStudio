"""The folders in Documents, and the model cache that uses copies."""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

from voiceCloningStudio import appConfig
from voiceCloningStudio.services.voiceCloning import modelCacheService, studioFoldersService


def makeModel(cache: Path, name: str, files: dict[str, bytes]) -> Path:
    snapshot = cache / name / "snapshots" / "abc123"
    snapshot.mkdir(parents=True)
    for fileName, data in files.items():
        (snapshot / fileName).write_bytes(data)
    return snapshot


def testFoldersAreCreatedAndOldFilesAreCopied(tmp_path) -> None:
    oldVoice = appConfig.legacyVoicesDir / "voice1"
    oldVoice.mkdir(parents=True)
    (oldVoice / "reference.wav").write_bytes(b"voice")
    appConfig.legacyWorkingDir.mkdir(parents=True)
    (appConfig.legacyWorkingDir / "currentReference.wav").write_bytes(b"clip")

    studioFoldersService.prepareStudioFolders()

    assert appConfig.modelsDir.is_dir()
    assert appConfig.generatedVoicesDir == tmp_path / "studio" / "Generated Voices"
    assert appConfig.generatedVoicesDir.is_dir()
    assert (appConfig.voicesDir / "voice1" / "reference.wav").read_bytes() == b"voice"
    assert (appConfig.workingDir / "currentReference.wav").read_bytes() == b"clip"
    # Copied, not moved: the old places stay as they were.
    assert (oldVoice / "reference.wav").is_file()
    assert (appConfig.legacyWorkingDir / "currentReference.wav").is_file()


def testNewerFilesInTheNewFoldersAreKept(tmp_path) -> None:
    appConfig.legacyWorkingDir.mkdir(parents=True)
    (appConfig.legacyWorkingDir / "currentReference.wav").write_bytes(b"old")
    appConfig.workingDir.mkdir(parents=True)
    (appConfig.workingDir / "currentReference.wav").write_bytes(b"new")

    studioFoldersService.prepareStudioFolders()

    assert (appConfig.workingDir / "currentReference.wav").read_bytes() == b"new"


def testModelsAreCopiedFromWorkbenchFirstThenTheDefaultCache() -> None:
    makeModel(appConfig.workbenchModelsDir, "models--tts-hub--XTTS-v2", {"config.json": b"wb"})
    makeModel(appConfig.workbenchModelsDir, "models--ResembleAI--chatterbox", {"s3gen.pt": b"c"})
    makeModel(appConfig.defaultHubCacheDir, "models--tts-hub--XTTS-v2", {"LICENSE.txt": b"hub"})
    makeModel(appConfig.defaultHubCacheDir, "models--Zyphra--Zonos-v0.1-transformer", {"m": b"z"})
    (appConfig.defaultHubCacheDir / ".locks").mkdir()

    studioFoldersService.prepareStudioFolders()

    xtts = appConfig.modelsDir / "models--tts-hub--XTTS-v2" / "snapshots" / "abc123"
    assert (xtts / "config.json").read_bytes() == b"wb"
    assert (appConfig.modelsDir / "models--ResembleAI--chatterbox").is_dir()
    assert (appConfig.modelsDir / "models--Zyphra--Zonos-v0.1-transformer").is_dir()
    assert not (appConfig.modelsDir / ".locks").exists()
    assert not list(appConfig.modelsDir.glob("*.copying"))
    # The sources are untouched.
    assert (appConfig.defaultHubCacheDir / "models--tts-hub--XTTS-v2").is_dir()


def testASnapshotFileLeftInBlobsIsRestored(tmp_path) -> None:
    repo = appConfig.modelsDir / "models--tts-hub--XTTS-v2"
    snapshot = repo / "snapshots" / "abc123"
    snapshot.mkdir(parents=True)
    (snapshot / "model.pth").write_bytes(b"model")
    (repo / "blobs").mkdir()
    (repo / "blobs" / "601c").write_bytes(b"config")
    (repo / "trees").mkdir()
    (repo / "trees" / "abc123.json").write_text(json.dumps(
        {"files": {"config.json": {"blob_id": "601c"}, "model.pth": {"blob_id": "ffff"}}}))

    studioFoldersService.prepareStudioFolders()

    assert (snapshot / "config.json").read_bytes() == b"config"


def testTheModelCachePointsAtTheModelsFolder(monkeypatch) -> None:
    for name in ("HF_HOME", "HF_HUB_CACHE", "HUGGINGFACE_HUB_CACHE", "HF_HUB_DISABLE_SYMLINKS"):
        monkeypatch.setenv(name, os.environ.get(name, ""))
    modelCacheService.useModelCache()
    assert os.environ["HF_HUB_CACHE"] == str(appConfig.modelsDir)
    assert os.environ["HF_HOME"] == str(appConfig.modelsDir)
    assert os.environ["HF_HUB_DISABLE_SYMLINKS"] == "1"


def testWorkersGetTheModelsFolder() -> None:
    environment = modelCacheService.workerEnvironment({"PATH": "x"})
    assert environment["HF_HUB_CACHE"] == str(appConfig.modelsDir)
    assert environment["HF_HUB_DISABLE_SYMLINKS"] == "1"
    assert environment["PATH"] == "x"


def testOldHuggingFaceHubIsToldToUseCopies(monkeypatch) -> None:
    """huggingface_hub 0.36 has no HF_HUB_DISABLE_SYMLINKS; it is patched instead."""
    import types

    hub = types.ModuleType("huggingface_hub")
    constants = types.ModuleType("huggingface_hub.constants")
    fileDownload = types.ModuleType("huggingface_hub.file_download")
    fileDownload.are_symlinks_supported = lambda cache_dir=None: True
    hub.constants = constants
    monkeypatch.setitem(__import__("sys").modules, "huggingface_hub", hub)
    monkeypatch.setitem(__import__("sys").modules, "huggingface_hub.constants", constants)
    monkeypatch.setitem(__import__("sys").modules, "huggingface_hub.file_download", fileDownload)

    modelCacheService.useCopiesIfLoaded()

    assert fileDownload.are_symlinks_supported() is False


def testACopiedModelWithoutRefsGetsThemFromTheDefaultCache() -> None:
    quebec = "models--tontate--f5-tts-quebec-french-finetune"
    makeModel(appConfig.workbenchModelsDir, quebec,
              {"model_quebec_v1.safetensors": b"qc"})
    makeModel(appConfig.defaultHubCacheDir, quebec,
              {"model_quebec_v1.safetensors": b"qc"})
    refs = appConfig.defaultHubCacheDir / quebec / "refs"
    refs.mkdir()
    (refs / "main").write_text("abc123")

    studioFoldersService.prepareStudioFolders()

    copied = appConfig.modelsDir / quebec / "refs" / "main"
    assert copied.read_text() == "abc123"


def makeEarlierVoice() -> None:
    oldVoice = appConfig.legacyVoicesDir / "voice1"
    oldVoice.mkdir(parents=True)
    (oldVoice / "reference.wav").write_bytes(b"voice")


def testFreshInstallCopiesEarlierVoicesOnce() -> None:
    makeEarlierVoice()

    studioFoldersService.prepareStudioFolders()

    assert (appConfig.voicesDir / "voice1" / "reference.wav").read_bytes() == b"voice"
    assert not (appConfig.studioDir / studioFoldersService.unfinishedCopyName).exists()


def testDeletedVoiceAndWorkingFileStayDeletedAfterRestart() -> None:
    makeEarlierVoice()
    appConfig.legacyWorkingDir.mkdir(parents=True)
    (appConfig.legacyWorkingDir / "currentReference.wav").write_bytes(b"clip")
    studioFoldersService.prepareStudioFolders()

    shutil.rmtree(appConfig.voicesDir / "voice1")
    (appConfig.workingDir / "currentReference.wav").unlink()
    studioFoldersService.prepareStudioFolders()

    assert not (appConfig.voicesDir / "voice1").exists()
    assert not (appConfig.workingDir / "currentReference.wav").exists()
    assert (appConfig.legacyVoicesDir / "voice1" / "reference.wav").is_file()


def testExistingFolderIsNotFilledAgain() -> None:
    makeEarlierVoice()
    appConfig.voicesDir.mkdir(parents=True)

    studioFoldersService.prepareStudioFolders()

    assert not list(appConfig.voicesDir.iterdir())


def testFailedCopyIsTriedAgainAtTheNextStart(monkeypatch) -> None:
    makeEarlierVoice()

    def failHalfway(_source: object, destination: Path) -> None:
        destination.mkdir()
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        patch.setattr(studioFoldersService.shutil, "copytree", failHalfway)
        studioFoldersService.prepareStudioFolders()
    assert not (appConfig.voicesDir / "voice1").exists()

    studioFoldersService.prepareStudioFolders()

    assert (appConfig.voicesDir / "voice1" / "reference.wav").is_file()
