"""Save Voice... sits in Reference Clip and saves each new clip once."""

from __future__ import annotations

import threading

import pytest

from voiceCloningStudio.services import languageService
from voiceCloningStudio.services.voiceCloning import audioFileService
from voiceCloningStudio.services.voiceCloning.audioFileService import loadAudio, saveWav
from voiceCloningStudio.services.voiceCloning.inputLevelService import PeakTracker
from voiceCloningStudio.services.voiceCloning.voiceProfileService import VoiceProfileService
from voiceCloningStudio.ui.voiceCloning.voiceTab import VoiceTab


class FakeRecorder:
    def __init__(self, clip) -> None:
        self.clip = clip
        self.isRecording = False
        self.elapsedSeconds = 0.0
        self.gain = 1.0
        self.level = PeakTracker()

    def start(self, microphone=None) -> None:
        self.isRecording = True

    def stop(self):
        self.isRecording = False
        return self.clip


@pytest.fixture
def setup(qtbot, toneClip, fakePlayback, monkeypatch):
    recorder = FakeRecorder(toneClip(2.0))
    tab = VoiceTab(recorder=recorder, playback=fakePlayback)
    qtbot.addWidget(tab)
    monkeypatch.setattr(tab.profilesView, "askName", lambda _title, text="": "New Voice")
    yield tab
    tab.shutdown()


def record(tab) -> None:
    tab.referenceView.onRecordClicked()
    tab.referenceView.onRecordClicked()


def testSaveButtonIsRightAfterStopAndDisabledWithNoClip(setup, qtbot) -> None:
    ref = setup.referenceView
    setup.resize(900, 700)
    setup.show()
    qtbot.wait(50)
    save = ref.saveButton
    assert ref.isAncestorOf(save)
    assert not setup.profilesView.isAncestorOf(save)
    layout = ref.clipButtons
    assert layout.indexOf(save) == layout.indexOf(ref.playStopButton) + 1
    assert save.x() > ref.playStopButton.x()
    assert not save.isEnabled()


def testNewRecordingIsSavedOnlyOnce(setup, qtbot, monkeypatch, toneClip) -> None:
    tab = setup
    ref, save = tab.referenceView, tab.referenceView.saveButton
    ref.onRecordClicked()
    assert not save.isEnabled()
    ref.onRecordClicked()
    assert save.isEnabled()

    monkeypatch.setattr(tab.profilesView, "askName", lambda _title, text="": None)
    save.click()
    assert save.isEnabled()
    assert tab.profilesView.profileList.count() == 0

    monkeypatch.setattr(tab.profilesView, "askName", lambda _title, text="": "New Voice")
    save.click()
    assert not save.isEnabled()
    qtbot.waitUntil(lambda: tab.profilesView.profileList.count() == 1, timeout=5000)
    assert not save.isEnabled()

    ref.onRecordClicked()
    assert not save.isEnabled()
    ref.recorder.clip = toneClip(3.0)
    ref.onRecordClicked()
    assert save.isEnabled()


def testLoadedFileIsNewAndCanBeSaved(setup, qtbot, tmp_path, toneClip) -> None:
    tab = setup
    ref = tab.referenceView
    path = saveWav(toneClip(2.0), tmp_path / "imported.wav")
    ref.onAudioFileLoaded(loadAudio(path), path)
    assert ref.saveButton.isEnabled()


def testUsingASavedVoiceDisablesSave(setup, qtbot, toneClip) -> None:
    tab = setup
    record(tab)
    saved = VoiceProfileService().saveProfile("Anna", toneClip(2.0))
    tab.profilesView.refreshProfiles(selectId=saved.profileId)
    assert tab.referenceView.saveButton.isEnabled()

    tab.profilesView.useButton.click()

    qtbot.waitUntil(
        lambda: tab.referenceView.referencePath == saved.audioPath, timeout=5000
    )
    assert not tab.referenceView.saveButton.isEnabled()


@pytest.mark.parametrize("saveFails", [False, True])
def testLateWorkingCopyDoesNotReplaceASavedVoice(
    setup, qtbot, toneClip, monkeypatch, saveFails
) -> None:
    tab = setup
    ref = tab.referenceView
    saved = VoiceProfileService().saveProfile("Anna", toneClip(2.0))
    tab.profilesView.refreshProfiles(selectId=saved.profileId)
    release = threading.Event()
    realSave = audioFileService.saveWav

    def slowSave(clip, path):
        assert release.wait(5)
        if saveFails:
            raise audioFileService.AudioFileError("could not write the working copy")
        return realSave(clip, path)

    monkeypatch.setattr(audioFileService, "saveWav", slowSave)
    errors: list[str] = []
    ref.errorMessage.connect(lambda title, message: errors.append(message))
    try:
        record(tab)
        tab.profilesView.useButton.click()
        qtbot.waitUntil(lambda: ref.referencePath == saved.audioPath, timeout=5000)
    finally:
        release.set()
    qtbot.waitUntil(lambda: not ref.tasks.isBusy, timeout=5000)
    qtbot.wait(20)

    assert ref.referencePath == saved.audioPath
    assert not ref.saveButton.isEnabled()
    assert errors == []


def testOlderRecordingDoesNotOverwriteANewerWorkingCopy(setup, qtbot, toneClip) -> None:
    tab = setup
    ref = tab.referenceView
    started = threading.Event()
    release = threading.Event()
    realSave = audioFileService.saveWav
    first = toneClip(2.0)
    second = toneClip(3.0)

    def slowSave(clip, path):
        if clip is first:
            started.set()
            assert release.wait(5)
        return realSave(clip, path)

    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setattr(audioFileService, "saveWav", slowSave)
        try:
            ref.setClip(first, "First", None)
            assert started.wait(5)
            ref.setClip(second, "Second", None)
            qtbot.wait(100)
        finally:
            release.set()
        qtbot.waitUntil(lambda: not ref.tasks.isBusy, timeout=5000)
        qtbot.wait(20)

    assert ref.clip is second
    assert ref.referencePath is not None
    assert loadAudio(ref.referencePath).durationSeconds == pytest.approx(3.0, abs=0.01)


def testRecordingDisablesSaveOfAnUnsavedClipUntilItEnds(setup) -> None:
    tab = setup
    record(tab)
    tab.referenceView.onRecordClicked()
    assert not tab.referenceView.saveButton.isEnabled()
    tab.referenceView.onRecordClicked()
    assert tab.referenceView.saveButton.isEnabled()


def testFailedSaveCanBeTriedAgain(setup, qtbot, toneClip) -> None:
    tab = setup
    VoiceProfileService().saveProfile("New Voice", toneClip(1.0))
    record(tab)
    with qtbot.waitSignal(tab.profilesView.errorMessage, timeout=5000):
        tab.referenceView.saveButton.click()
    assert tab.referenceView.saveButton.isEnabled()


def testFinishingASaveDoesNotDisableSavingANewerClip(setup, qtbot, toneClip, monkeypatch) -> None:
    tab = setup
    gate = threading.Event()
    realSave = tab.profilesView.service.saveProfile

    def slowSave(name, clip):
        gate.wait(5)
        return realSave(name, clip)

    monkeypatch.setattr(tab.profilesView.service, "saveProfile", slowSave)
    record(tab)
    tab.referenceView.saveButton.click()
    assert not tab.referenceView.saveButton.isEnabled()
    tab.referenceView.setClip(toneClip(3.0), "Another", None)
    assert tab.referenceView.saveButton.isEnabled()
    gate.set()
    qtbot.waitUntil(lambda: tab.profilesView.profileList.count() == 1, timeout=5000)
    qtbot.wait(50)
    assert tab.referenceView.saveButton.isEnabled()


def testLanguageChangeKeepsSaveState(setup) -> None:
    tab = setup
    record(tab)
    languageService.setLanguage("fr", persist=False)
    assert tab.referenceView.saveButton.text() == "Sauvegarder la voix..."
    assert tab.referenceView.saveButton.isEnabled()
