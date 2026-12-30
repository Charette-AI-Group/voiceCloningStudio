"""Tests for the voice profiles list and the Voice tab wiring."""

from __future__ import annotations

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QSizePolicy

from voiceCloningStudio.services.voiceCloning.voiceProfileService import VoiceProfileService
from voiceCloningStudio.ui.voiceCloning.voiceProfilesView import VoiceProfilesView
from voiceCloningStudio.ui.voiceCloning.voiceTab import VoiceTab


def testSaveChooseRenameDelete(qtbot, toneClip, monkeypatch) -> None:
    clip = toneClip(7.0)
    view = VoiceProfilesView(lambda: clip, VoiceProfileService())
    qtbot.addWidget(view)
    assert not view.useButton.isEnabled()

    monkeypatch.setattr(view, "askName", lambda title, text="": "Anna")
    view.saveButton.click()
    qtbot.waitUntil(lambda: view.profileList.count() == 1, timeout=5000)
    assert view.selectedProfile().name == "Anna"
    assert view.useButton.isEnabled()

    with qtbot.waitSignal(view.profileChosen) as chosen:
        view.useButton.click()
    assert chosen.args[0].name == "Anna"

    monkeypatch.setattr(view, "askName", lambda title, text="": "Bella")
    with qtbot.waitSignal(view.profileRenamed):
        view.renameButton.click()
    assert view.profileList.item(0).text().startswith("Bella")

    monkeypatch.setattr(view, "confirmDelete", lambda profile: True)
    with qtbot.waitSignal(view.profileDeleted):
        view.deleteButton.click()
    assert view.profileList.count() == 0


def testSavingWithoutAClipGivesGuidance(qtbot) -> None:
    view = VoiceProfilesView(lambda: None)
    qtbot.addWidget(view)

    with qtbot.waitSignal(view.statusMessage) as blocker:
        view.saveButton.click()

    assert "Load or record" in blocker.args[0]


def testADuplicateNameGoesToTheErrorSignal(qtbot, toneClip, monkeypatch) -> None:
    clip = toneClip(1.0)
    VoiceProfileService().saveProfile("Anna", clip)
    view = VoiceProfilesView(lambda: clip)
    qtbot.addWidget(view)
    monkeypatch.setattr(view, "askName", lambda title, text="": "anna")

    with qtbot.waitSignal(view.errorMessage, timeout=5000) as blocker:
        view.saveButton.click()

    assert "already exists" in blocker.args[1]


def testChoosingAProfileMakesItTheReference(qtbot, toneClip, fakePlayback) -> None:
    profile = VoiceProfileService().saveProfile("Anna", toneClip(8.0))
    tab = VoiceTab(playback=fakePlayback)
    qtbot.addWidget(tab)

    with qtbot.waitSignal(tab.referenceReady, timeout=5000) as blocker:
        tab.profilesView.profileChosen.emit(profile)

    assert blocker.args == [profile.audioPath, "Anna"]


def testDeletingTheProfileInUseClearsTheReference(qtbot, toneClip, fakePlayback) -> None:
    profile = VoiceProfileService().saveProfile("Anna", toneClip(8.0))
    tab = VoiceTab(playback=fakePlayback)
    qtbot.addWidget(tab)
    with qtbot.waitSignal(tab.referenceReady, timeout=5000):
        tab.profilesView.profileChosen.emit(profile)

    with qtbot.waitSignal(tab.referenceReady) as blocker:
        tab.profilesView.profileDeleted.emit(profile)

    assert blocker.args == [None, ""]
    assert tab.referenceView.clip is None


def testTheWordingIsSavedVoicesNotProfiles(qtbot) -> None:
    from voiceCloningStudio.services import languageService, stringTable

    tab = VoiceTab()
    qtbot.addWidget(tab)
    view = tab.profilesView

    assert view.group.title() == "Saved Voices"
    assert [b.text() for b in (tab.referenceView.saveButton, view.useButton, view.renameButton,
                               view.deleteButton)] == ["Save Voice...", "Use Voice", "Rename...",
                                                       "Delete"]
    languageService.setLanguage(languageService.french, persist=False)
    assert view.group.title() == "Voix sauvegardées"
    assert tab.referenceView.saveButton.text() == "Sauvegarder la voix..."
    for englishText, frenchText in stringTable.strings.values():
        assert "profile" not in englishText.lower()
        assert "profil" not in frenchText.lower()


def testTheListIsFiveRowsTallAndScrollsBeyond(qtbot, toneClip) -> None:
    service = VoiceProfileService()
    for index in range(5):
        service.saveProfile(f"Voice {index:02d}", toneClip(0.2))
    view = VoiceProfilesView(lambda: None, service)
    qtbot.addWidget(view)
    view.show()
    qtbot.waitUntil(lambda: view.profileList.count() == 5, timeout=5000)
    profileList = view.profileList

    rows = (profileList.height() - 2 * profileList.frameWidth()) / profileList.sizeHintForRow(0)
    assert rows == pytest.approx(5, abs=0.01)
    assert profileList.minimumHeight() == profileList.maximumHeight()
    assert view.sizePolicy().verticalPolicy() == QSizePolicy.Policy.Maximum
    assert profileList.verticalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAsNeeded
    qtbot.waitUntil(lambda: profileList.verticalScrollBar().maximum() == 0, timeout=2000)

    for index in range(5, 7):
        service.saveProfile(f"Voice {index:02d}", toneClip(0.2))
    view.refreshProfiles()
    qtbot.waitUntil(lambda: profileList.count() == 7, timeout=5000)
    qtbot.waitUntil(lambda: profileList.verticalScrollBar().maximum() > 0, timeout=2000)
    assert profileList.height() == profileList.minimumHeight()


def testTheVoiceTabGivesSpareHeightToTheTextToRead(qtbot, fakePlayback) -> None:
    tab = VoiceTab(playback=fakePlayback)
    qtbot.addWidget(tab)
    tab.resize(900, 700)
    tab.show()
    listHeight = tab.profilesView.profileList.height()
    editHeight = tab.referenceView.readAloudView.textEdit.height()

    tab.resize(900, 900)
    qtbot.waitUntil(
        lambda: tab.referenceView.readAloudView.textEdit.height() >= editHeight + 150, timeout=2000
    )
    assert tab.profilesView.profileList.height() == listHeight
