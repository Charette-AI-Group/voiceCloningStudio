"""Renaming a saved voice keeps the current clip and Generate pointing to it."""

from __future__ import annotations

from voiceCloningStudio.services.voiceCloning import voiceFolderService
from voiceCloningStudio.services.voiceCloning.savedVoicePreviewService import loadPreview
from voiceCloningStudio.ui.mainWindow import MainWindow


def testRenameUpdatesCurrentClipGenerationAndDeletion(qtbot, monkeypatch, toneClip) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    profiles = window.voiceTab.profilesView
    profile = profiles.service.saveProfile("Anna", toneClip(7))
    profiles.refreshProfiles(selectId=profile.profileId)

    profiles.useButton.click()
    qtbot.waitUntil(
        lambda: window.generateView.referencePath == profile.audioPath, timeout=5000)

    since = voiceFolderService.mark()
    monkeypatch.setattr(profiles, "askName", lambda _title, text="": "ANNA")
    profiles.renameButton.click()

    newPath = profiles.selectedProfile().audioPath
    assert newPath.parent.name == "ANNA"
    assert window.voiceTab.referenceView.referencePath.name == "reference.wav"
    assert window.voiceTab.referenceView.referencePath.parent.name == "ANNA"
    assert window.generateView.referencePath.parent.name == "ANNA"
    assert "ANNA" in window.generateView.voiceLabel.text()
    assert loadPreview(profile, since).durationSeconds > 6

    # A rename that happens before a chosen voice finishes loading is followed too.
    current = profiles.selectedProfile()
    window.voiceTab.referenceView.clearClip()
    profiles.useButton.click()
    monkeypatch.setattr(profiles, "askName", lambda _title, text="": "Bella")
    profiles.renameButton.click()
    bella = profiles.selectedProfile()
    assert bella.profileId == current.profileId
    qtbot.waitUntil(
        lambda: window.voiceTab.referenceView.referencePath == bella.audioPath, timeout=5000)
    assert window.generateView.referencePath == bella.audioPath

    monkeypatch.setattr(profiles, "confirmDelete", lambda _profile: True)
    profiles.deleteButton.click()
    assert window.voiceTab.referenceView.clip is None
    assert not bella.audioPath.parent.exists()
