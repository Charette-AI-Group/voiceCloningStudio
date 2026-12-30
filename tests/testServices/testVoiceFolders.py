"""Saved voice folders are named after the voices."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from voiceCloningStudio import appConfig
from voiceCloningStudio.models.voiceModels import DeviceInfo, SynthesisRequest
from voiceCloningStudio.services.voiceCloning import studioFoldersService, voiceFolderService
from voiceCloningStudio.services.voiceCloning.synthesisService import (
    SynthesisCallbacks,
    SynthesisService,
)
from voiceCloningStudio.services.voiceCloning.voiceFolderService import safeFolderName
from voiceCloningStudio.services.voiceCloning.voiceProfileService import VoiceProfileService


def folderNames(root: Path) -> list[str]:
    return sorted(item.name for item in root.iterdir())


def oldVoice(root: Path, folderName: str, name: str, createdAt: str = "2026-01-01") -> Path:
    folder = root / folderName
    folder.mkdir(parents=True)
    (folder / "reference.wav").write_bytes(("audio " + name).encode("utf-8"))
    (folder / "profile.json").write_text(
        json.dumps({"name": name, "createdAt": createdAt, "durationSeconds": 2.0}),
        encoding="utf-8",
    )
    return folder


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Éloïse Ça", "Éloïse Ça"),
        ('a<b>c:d"e/f\\g|h?i*j', "a_b_c_d_e_f_g_h_i_j"),
        ("tab\there", "tab_here"),
        ("Voice... ", "Voice"),
        (".", "Voice"),
        ("..", "Voice"),
        ("...", "Voice"),
        ("", "Voice"),
        ("   ", "Voice"),
        ("CON", "_CON"),
        ("nul", "_nul"),
        ("COM1", "_COM1"),
        ("lpt9.txt", "_lpt9.txt"),
        ("COM¹", "_COM¹"),
        ("AUX .old", "_AUX .old"),
        ("Console", "Console"),
        ("../outside", ".._outside"),
    ],
)
def testFolderNamesAreValidOnWindows(name, expected) -> None:
    assert safeFolderName(name) == expected


def testLongFolderNamesAreShortened() -> None:
    assert len(safeFolderName("a" * 300)) == voiceFolderService.maxFolderLength
    assert safeFolderName("a" * 79 + ". .bcd") == "a" * 79
    emoji = safeFolderName("😀" * 100)
    assert len(emoji.encode("utf-16-le")) // 2 <= voiceFolderService.maxFolderLength


def testSavingKeepsTheDisplayedNameAndAvoidsFolderCollisions(tmp_path, toneClip) -> None:
    root = tmp_path / "voices"
    service = VoiceProfileService(root)
    first = service.saveProfile("A?B", toneClip(1))
    second = service.saveProfile("a*b", toneClip(1))
    third = service.saveProfile("CON.", toneClip(1))
    root.joinpath("Blocker").write_text("a file", encoding="utf-8")
    fourth = service.saveProfile("blocker", toneClip(1))

    assert first.name == "A?B"
    assert first.audioPath.parent.name == "A_B"
    assert second.audioPath.parent.name == "a_b (2)"
    assert third.name == "CON."
    assert third.audioPath.parent.name == "_CON"
    assert fourth.audioPath.parent.name == "blocker (2)"
    data = json.loads((first.audioPath.parent / "profile.json").read_text(encoding="utf-8"))
    assert data["name"] == "A?B"
    assert data["id"] == first.profileId


def testRenamingMovesTheFolderEvenWhenOnlyCaseChanges(tmp_path, toneClip) -> None:
    root = tmp_path / "voices"
    service = VoiceProfileService(root)
    profile = service.saveProfile("Anna", toneClip(1))
    audio = profile.audioPath.read_bytes()

    renamed = service.renameProfile(profile, "Élise")
    assert folderNames(root) == ["Élise"]
    assert renamed.profileId == profile.profileId
    assert renamed.audioPath.read_bytes() == audio

    upper = service.renameProfile(renamed, "ÉLISE")
    assert folderNames(root) == ["ÉLISE"]
    assert upper.name == "ÉLISE"
    assert service.listProfiles() == [upper]

    service.saveProfile("X_Y", toneClip(1))
    collision = service.renameProfile(upper, "X?Y")
    assert collision.audioPath.parent.name == "X_Y (2)"
    assert len(service.listProfiles()) == 2


def testMigrationRenamesOldFoldersAndKeepsTheirContents(tmp_path) -> None:
    root = tmp_path / "voices"
    old = oldVoice(root, "a" * 32, "Hélène")
    (old / "extra.txt").write_text("extra", encoding="utf-8")
    oldVoice(root, "b" * 32, "HÉLÈNE", "2026-01-02")
    unrelated = root / "Other"
    unrelated.mkdir()
    (unrelated / "notes.txt").write_text("leave me", encoding="utf-8")
    broken = root / "broken"
    broken.mkdir()
    (broken / "profile.json").write_text("{", encoding="utf-8")
    (broken / "reference.wav").write_bytes(b"x")

    service = VoiceProfileService(root)
    service.migrateFolders()

    assert folderNames(root) == ["HÉLÈNE (2)", "Hélène", "Other", "broken"]
    assert (root / "Hélène" / "reference.wav").read_bytes() == "audio Hélène".encode()
    assert (root / "Hélène" / "extra.txt").read_text(encoding="utf-8") == "extra"
    assert {p.profileId for p in service.listProfiles()} == {"a" * 32, "b" * 32}

    service.migrateFolders()
    assert folderNames(root) == ["HÉLÈNE (2)", "Hélène", "Other", "broken"]


def testFailedFolderRenameKeepsTheVoiceAndIsRetried(tmp_path, monkeypatch, toneClip) -> None:
    root = tmp_path / "voices"
    locked = oldVoice(root, "a" * 32, "Locked", "2026-01-01")
    oldVoice(root, "b" * 32, "Free", "2026-01-02")
    original = Path.rename

    def failLocked(self: Path, target: Path) -> Path:
        if self.name in ("a" * 32, "Locked"):
            raise PermissionError("file in use")
        return original(self, target)

    service = VoiceProfileService(root)
    with monkeypatch.context() as patch:
        patch.setattr(Path, "rename", failLocked)
        service.migrateFolders()
        assert folderNames(root) == ["Free", "a" * 32]
        profile = next(p for p in service.listProfiles() if p.name == "Locked")
        renamed = service.renameProfile(profile, "New Name")
        assert renamed.name == "New Name"
        assert renamed.audioPath == locked / "reference.wav"
        assert renamed.audioPath.is_file()

    service.migrateFolders()
    assert folderNames(root) == ["Free", "New Name"]


def testEarlierCopyIsNotRepeatedAfterFolderMigration(toneClip) -> None:
    oldVoice(appConfig.legacyVoicesDir, "a" * 32, "Old Voice")
    studioFoldersService.prepareStudioFolders()
    service = VoiceProfileService()
    service.migrateFolders()
    studioFoldersService.prepareStudioFolders()
    service.migrateFolders()
    assert folderNames(appConfig.voicesDir) == ["Old Voice"]

    # Even if an interrupted copy is tried again, the renamed voice is recognized.
    marker = appConfig.studioDir / studioFoldersService.unfinishedCopyName
    marker.touch()
    studioFoldersService.prepareStudioFolders()
    assert folderNames(appConfig.voicesDir) == ["Old Voice"]

    shutil.rmtree(appConfig.voicesDir / "Old Voice")
    studioFoldersService.prepareStudioFolders()
    service.migrateFolders()
    assert folderNames(appConfig.voicesDir) == []
    assert (appConfig.legacyVoicesDir / ("a" * 32)).is_dir()


def testMigrationWaitsForAnUnfinishedEarlierCopy() -> None:
    appConfig.voicesDir.mkdir(parents=True)
    oldVoice(appConfig.voicesDir, "a" * 32, "Waiting")
    appConfig.studioDir.mkdir(parents=True, exist_ok=True)
    marker = appConfig.studioDir / studioFoldersService.unfinishedCopyName
    marker.touch()
    service = VoiceProfileService()
    service.migrateFolders()
    assert folderNames(appConfig.voicesDir) == ["a" * 32]
    marker.unlink()
    service.migrateFolders()
    assert folderNames(appConfig.voicesDir) == ["Waiting"]


def testAnotherVoiceWithTheOldFolderNameDoesNotBlockTheEarlierCopy(toneClip) -> None:
    appConfig.voicesDir.mkdir(parents=True)
    service = VoiceProfileService()
    service.saveProfile("a" * 32, toneClip(1))
    oldVoice(appConfig.legacyVoicesDir, "a" * 32, "Earlier")
    appConfig.studioDir.mkdir(parents=True, exist_ok=True)
    (appConfig.studioDir / studioFoldersService.unfinishedCopyName).touch()

    studioFoldersService.prepareStudioFolders()
    service.migrateFolders()
    assert {p.name for p in service.listProfiles()} == {"a" * 32, "Earlier"}


def testQueuedGenerationUsesTheRenamedFolder(tmp_path, toneClip, fakeEngine) -> None:
    service = VoiceProfileService(tmp_path / "voices")
    profile = service.saveProfile("Before", toneClip(1))
    request = SynthesisRequest(
        "Hello.", "en", profile.audioPath, referenceMark=voiceFolderService.mark())
    renamed = service.renameProfile(profile, "After")
    callbacks = SynthesisCallbacks(
        onStatus=lambda _text: None,
        onProgress=lambda _done, _total: None,
        isCancelled=lambda: False,
    )
    SynthesisService(fakeEngine, isModelDownloaded=lambda: True).synthesize(
        request, DeviceInfo("cpu"), callbacks)
    assert fakeEngine.voices == [renamed.audioPath]
