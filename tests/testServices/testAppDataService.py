"""Settings and the log live in Documents, copied once from the old folder."""

from __future__ import annotations

import importlib.util

import pytest

from voiceCloningStudio import appConfig, main
from voiceCloningStudio.services import appDataService
from voiceCloningStudio.services.voiceCloning import studioFoldersService


def makeOldFiles() -> None:
    appConfig.legacyAppDataDir.mkdir(parents=True)
    (appConfig.legacyAppDataDir / "settings.ini").write_text("[interface]\nlanguage=fr\n")
    (appConfig.legacyAppDataDir / "voiceCloningStudio.log").write_text("old line")
    (appConfig.legacyAppDataDir / "voiceCloningStudio.log.1").write_text("older line")


def testRealPathsAreInTheAppDataFolderInDocuments() -> None:
    # A fresh copy of the module: the tests redirect the shared one.
    spec = importlib.util.spec_from_file_location("freshConfig", appConfig.__file__)
    fresh = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fresh)

    folder = fresh.documentsDir() / "Voice Cloning Studio" / "App Data"
    assert fresh.settingsFile == folder / "settings.ini"
    assert fresh.logFile == folder / "voiceCloningStudio.log"


def testOldSettingsAndLogsAreCopiedOnceAndKept() -> None:
    makeOldFiles()

    copied = appDataService.prepareAppData()

    assert sorted(path.name for path in copied) == [
        "settings.ini", "voiceCloningStudio.log", "voiceCloningStudio.log.1",
    ]
    assert "language=fr" in (appConfig.appDataDir / "settings.ini").read_text()
    assert (appConfig.legacyAppDataDir / "settings.ini").is_file()


def testRemovedSettingsAreNotCopiedAgain() -> None:
    makeOldFiles()
    appDataService.prepareAppData()
    (appConfig.appDataDir / "settings.ini").unlink()

    assert appDataService.prepareAppData() == []
    assert not (appConfig.appDataDir / "settings.ini").exists()


def testDeletedVoiceStaysDeletedWithTheAppDataFolder() -> None:
    voice = appConfig.legacyVoicesDir / "voice1"
    voice.mkdir(parents=True)
    (voice / "reference.wav").write_bytes(b"voice")
    studioFoldersService.prepareStudioFolders()
    assert appConfig.appDataDir.is_dir()
    (appConfig.voicesDir / "voice1" / "reference.wav").unlink()
    (appConfig.voicesDir / "voice1").rmdir()

    appDataService.prepareAppData()
    studioFoldersService.prepareStudioFolders()

    assert not (appConfig.voicesDir / "voice1").exists()


def testAFailedCopyIsReportedAndTriedAgain(monkeypatch) -> None:
    makeOldFiles()

    def fail(*_args: object) -> None:
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        patch.setattr(appDataService.shutil, "copy2", fail)
        with pytest.raises(OSError):
            appDataService.prepareAppData()

    assert len(appDataService.prepareAppData()) == 3


def testUnusableDocumentsFolderIsReportedAndTheAppStops(tmp_path, monkeypatch, qapp) -> None:
    blocker = tmp_path / "notAFolder"
    blocker.write_text("a file where the folder should be")
    monkeypatch.setattr(appConfig, "studioDir", blocker / "Voice Cloning Studio")
    monkeypatch.setattr(appConfig, "appDataDir", blocker / "Voice Cloning Studio" / "App Data")
    shown: list[str] = []
    monkeypatch.setattr(
        main.errorDialog, "showError", lambda _parent, title, message: shown.append(message)
    )
    monkeypatch.setattr(qapp, "quit", lambda: None)

    assert main.main() == 1
    assert "App Data" in shown[0]
    assert not appConfig.legacyAppDataDir.exists()
