"""Tests for saving, renaming, and deleting voice profiles."""

from __future__ import annotations

import numpy as np
import pytest

from voiceCloningStudio import appConfig
from voiceCloningStudio.models.voiceModels import AudioClip
from voiceCloningStudio.services.voiceCloning.voiceProfileService import (
    VoiceProfileError,
    VoiceProfileService,
)


@pytest.fixture
def service(tmp_path) -> VoiceProfileService:
    return VoiceProfileService(tmp_path / "voices")


def testSaveListRenameDelete(service, toneClip) -> None:
    profile = service.saveProfile("  My   Voice ", toneClip(7.0))

    assert profile.name == "My Voice"
    assert profile.audioPath.is_file()
    assert profile.durationSeconds == pytest.approx(7.0)
    assert service.listProfiles() == [profile]

    assert profile.audioPath.parent.name == "My Voice"
    renamed = service.renameProfile(profile, "Other Voice")
    assert [p.name for p in service.listProfiles()] == ["Other Voice"]
    assert renamed.audioPath.parent.name == "Other Voice"
    assert renamed.audioPath.is_file()
    assert not profile.audioPath.parent.exists()

    service.deleteProfile(renamed)
    assert service.listProfiles() == []
    assert not renamed.audioPath.parent.exists()


def testDefaultsToTheAppDataVoicesFolder(toneClip) -> None:
    profile = VoiceProfileService().saveProfile("Anna", toneClip(1.0))

    assert profile.audioPath.parent.parent == appConfig.voicesDir


def testDuplicateNamesAreRefusedIgnoringCase(service, toneClip) -> None:
    service.saveProfile("Anna", toneClip(1.0))

    with pytest.raises(VoiceProfileError, match="already exists"):
        service.saveProfile("anna", toneClip(1.0))


def testRenamingToTheSameNameInAnotherCaseIsAllowed(service, toneClip) -> None:
    profile = service.saveProfile("Anna", toneClip(1.0))

    assert service.renameProfile(profile, "ANNA").name == "ANNA"


def testEmptyNameAndEmptyClipAreRefused(service, toneClip) -> None:
    with pytest.raises(VoiceProfileError, match="name"):
        service.saveProfile("   ", toneClip(1.0))
    with pytest.raises(VoiceProfileError, match="no audio"):
        service.saveProfile("Silent", AudioClip(np.zeros(0, dtype=np.float32), 24000))


def testProfilesAreSortedByName(service, toneClip) -> None:
    for name in ("charlie", "Alpha", "bravo"):
        service.saveProfile(name, toneClip(0.5))

    assert [p.name for p in service.listProfiles()] == ["Alpha", "bravo", "charlie"]


def testACorruptProfileIsSkipped(service, toneClip) -> None:
    profile = service.saveProfile("Anna", toneClip(1.0))
    (profile.audioPath.parent / "profile.json").write_text("{ not json", encoding="utf-8")

    assert service.listProfiles() == []


def testDeleteRefusesFoldersOutsideTheVoicesFolder(service, tmp_path, toneClip) -> None:
    profile = service.saveProfile("Anna", toneClip(1.0))
    stranger = profile.__class__(
        "x", "Stranger", tmp_path / "elsewhere" / "reference.wav", "", 1.0
    )

    with pytest.raises(VoiceProfileError, match="outside"):
        service.deleteProfile(stranger)
