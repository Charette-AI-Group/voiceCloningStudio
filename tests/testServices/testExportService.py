"""Suggested folder and file names for exported generated speech."""

from __future__ import annotations

import datetime
import importlib.util

import pytest

from voiceCloningStudio import appConfig
from voiceCloningStudio.models.voiceModels import GeneratedInfo
from voiceCloningStudio.services.voiceCloning import exportService, studioFoldersService

createdAt = datetime.datetime(2026, 12, 31, 7, 26, 45)


def info(voice: str = "Francois2", model: str = "XTTS v2") -> GeneratedInfo:
    return GeneratedInfo(voice, model, createdAt)


def testConfiguredFolderIsInsideTheStudioFolder() -> None:
    # A separate copy, so the folders the tests use stay unchanged.
    spec = importlib.util.spec_from_file_location("separateAppConfig", appConfig.__file__)
    assert spec is not None and spec.loader is not None
    config = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(config)
    assert config.generatedVoicesDir == config.studioDir / "Generated Voices"


def testNameHasVoiceModelAndLocalTimeWithoutSeconds() -> None:
    path = exportService.defaultExportPath(info())
    assert path == appConfig.generatedVoicesDir / "Francois2 - XTTS v2 - 2026-12-31 07-26.wav"
    assert appConfig.generatedVoicesDir.is_dir()


@pytest.mark.parametrize(
    ("voice", "expected"),
    [
        ("Anna: a/b?", "Anna_ a_b_"),
        ("Élodie", "Élodie"),
        ("...", "Voice"),
        ("x" * 120, "x" * 80),
    ],
)
def testNameIsValidOnWindows(voice: str, expected: str) -> None:
    path = exportService.defaultExportPath(info(voice, "F5:TTS"))
    assert path.name == f"{expected} - F5_TTS - 2026-12-31 07-26.wav"


def testExistingFilesGetANumber() -> None:
    folder = appConfig.generatedVoicesDir
    folder.mkdir(parents=True)
    base = "Francois2 - XTTS v2 - 2026-12-31 07-26"
    (folder / f"{base}.wav").write_bytes(b"first")
    assert exportService.defaultExportPath(info()).name == f"{base} (2).wav"

    (folder / f"{base} (2).mp3").write_bytes(b"second")
    (folder / f"{base} (3).WAV").write_bytes(b"third")
    assert exportService.defaultExportPath(info()).name == f"{base} (4).wav"
    assert (folder / f"{base}.wav").read_bytes() == b"first"


def testPreparingFoldersKeepsExportedFiles() -> None:
    folder = appConfig.generatedVoicesDir
    studioFoldersService.prepareStudioFolders()
    exported = folder / "kept.wav"
    exported.write_bytes(b"sound")
    studioFoldersService.prepareStudioFolders()
    assert exported.read_bytes() == b"sound"
