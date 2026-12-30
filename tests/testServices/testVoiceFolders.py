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


def testPreviouslyMigratedVoicesCanBeListedAndRenamed(tmp_path) -> None:
    root = tmp_path / "voices"
    folder = oldVoice(root, "Hélène", "Hélène")
    metaPath = folder / "profile.json"
    data = json.loads(metaPath.read_text(encoding="utf-8"))
    data["id"] = "a" * 32
    metaPath.write_text(json.dumps(data), encoding="utf-8")

    service = VoiceProfileService(root)
    profiles = service.listProfiles()
    assert len(profiles) == 1
    assert profiles[0].profileId == "a" * 32
    assert profiles[0].name == "Hélène"
    renamed = service.renameProfile(profiles[0], "Marie")
    assert renamed.profileId == "a" * 32
    assert folderNames(root) == ["Marie"]
    assert renamed.audioPath.read_bytes() == "audio Hélène".encode()


def testFailedFolderRenameKeepsTheVoice(toneClip) -> None:
    service = VoiceProfileService()
    profile = service.saveProfile("Locked", toneClip(1))
    original = Path.rename

    def failLocked(self: Path, target: Path) -> Path:
        if self.name == "Locked":
            raise PermissionError("file in use")
        return original(self, target)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(Path, "rename", failLocked)
        renamed = service.renameProfile(profile, "New Name")
    assert renamed.name == "New Name"
    assert renamed.audioPath == profile.audioPath
    assert renamed.audioPath.is_file()

    renamed = service.renameProfile(renamed, "Another Name")
    assert folderNames(appConfig.voicesDir) == ["Another Name"]


def testEarlierCopyIsNotRepeatedAfterFoldersAreRenamed() -> None:
    oldVoice(appConfig.legacyVoicesDir, "a" * 32, "Old Voice")
    studioFoldersService.prepareStudioFolders()
    service = VoiceProfileService()
    profile = service.listProfiles()[0]
    service.renameProfile(profile, "Renamed Voice")
    studioFoldersService.prepareStudioFolders()
    assert folderNames(appConfig.voicesDir) == ["Renamed Voice"]

    # Even if an interrupted copy is tried again, the renamed voice is recognized.
    marker = appConfig.studioDir / studioFoldersService.unfinishedCopyName
    marker.touch()
    studioFoldersService.prepareStudioFolders()
    assert folderNames(appConfig.voicesDir) == ["Renamed Voice"]

    shutil.rmtree(appConfig.voicesDir / "Renamed Voice")
    studioFoldersService.prepareStudioFolders()
    assert folderNames(appConfig.voicesDir) == []
    assert (appConfig.legacyVoicesDir / ("a" * 32)).is_dir()


def testAnotherVoiceWithTheOldFolderNameDoesNotBlockTheEarlierCopy(toneClip) -> None:
    appConfig.voicesDir.mkdir(parents=True)
    service = VoiceProfileService()
    service.saveProfile("a" * 32, toneClip(1))
    oldVoice(appConfig.legacyVoicesDir, "a" * 32, "Earlier")
    appConfig.studioDir.mkdir(parents=True, exist_ok=True)
    (appConfig.studioDir / studioFoldersService.unfinishedCopyName).touch()

    studioFoldersService.prepareStudioFolders()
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
