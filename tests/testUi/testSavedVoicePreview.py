"""Listening to a saved voice: a preview that leaves the reference clip alone."""

from __future__ import annotations

import threading

import numpy as np
import pytest
from PySide6.QtCore import QPoint

from voiceCloningStudio.models.voiceModels import MicrophoneInfo, MicrophoneList
from voiceCloningStudio.services import languageService
from voiceCloningStudio.services.voiceCloning import savedVoicePreviewService
from voiceCloningStudio.services.voiceCloning.playbackService import PlaybackService
from voiceCloningStudio.services.voiceCloning.voiceProfileService import VoiceProfileService
from voiceCloningStudio.ui.voiceCloning.voiceProfilesView import VoiceProfilesView
from voiceCloningStudio.ui.voiceCloning.voiceTab import VoiceTab


class FakeStream:
    def __init__(self) -> None:
        self.active = True


class FakeAudioBackend:
    """The one sound output every player shares; nothing reaches the speakers."""

    def __init__(self) -> None:
        self.played: list[np.ndarray] = []
        self.stream: FakeStream | None = None
        self.fail = False

    @property
    def active(self) -> bool:
        return self.stream is not None and self.stream.active

    def play(self, data: np.ndarray, sampleRate: int) -> None:
        if self.fail:
            raise OSError("no speakers")
        self.stop()
        self.played.append(np.array(data))
        self.stream = FakeStream()

    def stop(self) -> None:
        if self.stream is not None:
            self.stream.active = False

    def get_stream(self) -> FakeStream:
        if self.stream is None:
            raise RuntimeError("nothing played")
        return self.stream


class FakeRecorder:
    def __init__(self, clip) -> None:
        from voiceCloningStudio.services.voiceCloning.inputLevelService import PeakTracker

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


class Setup:
    pass


@pytest.fixture
def setup(qtbot, toneClip):
    s = Setup()
    s.backend = FakeAudioBackend()
    s.service = VoiceProfileService()
    s.anna = s.service.saveProfile("Anna", toneClip(2.0))
    s.bella = s.service.saveProfile("Bella", toneClip(3.0))
    s.recorder = FakeRecorder(toneClip(2.0))
    s.tab = VoiceTab(
        recorder=s.recorder,
        playback=PlaybackService(s.backend),
        profileService=s.service,
        previewPlayback=PlaybackService(s.backend),
    )
    lister = MicrophoneList((MicrophoneInfo("Webcam", 1, "Windows WASAPI", True),))
    s.tab.referenceView.microphonePicker.lister = lambda _rescan: lister
    s.tab.referenceView.microphonePicker.refresh(rescan=False)
    s.reference = s.tab.referenceView
    s.profiles = s.tab.profilesView
    s.preview = s.profiles.previewView
    s.errors = []
    s.profiles.errorMessage.connect(lambda title, message: s.errors.append((title, message)))
    s.reference.setClip(toneClip(1.0), "Current", s.anna.audioPath)
    qtbot.addWidget(s.tab)

    def play(row: int = 1) -> None:
        s.profiles.profileList.setCurrentRow(row)
        s.preview.playStopButton.click()
        qtbot.waitUntil(lambda: s.preview.isPlaying, timeout=5000)

    def waitLoaded() -> None:
        qtbot.waitUntil(lambda: not s.preview.tasks.isBusy, timeout=5000)
        qtbot.wait(50)

    s.play = play
    s.waitLoaded = waitLoaded
    yield s
    s.tab.shutdown()


def testPlayNeedsASelectionAndStopEndsPlayback(setup) -> None:
    s = setup
    assert not s.preview.playStopButton.isEnabled()
    assert s.preview.playStopButton.text() == "Play"

    s.play(1)

    assert len(s.backend.played[-1]) == 3 * 24000
    assert s.backend.active
    assert s.preview.playStopButton.isEnabled() and s.preview.playStopButton.text() == "Stop"
    assert s.reference.playStopButton.text() == "Play"
    s.preview.playStopButton.click()
    assert not s.backend.active
    assert s.preview.playStopButton.isEnabled()
    assert s.preview.playStopButton.text() == "Play"
    assert s.reference.playStopButton.isEnabled()


def testListeningKeepsTheCurrentReferenceAndUseVoiceStillWorks(setup, qtbot) -> None:
    s = setup
    current = s.reference.clip
    ready = []
    s.tab.referenceReady.connect(lambda *args: ready.append(args))

    s.play(1)

    assert s.reference.clip is current
    assert ready == []
    s.profiles.useButton.click()
    qtbot.waitUntil(lambda: s.reference.referencePath == s.bella.audioPath, timeout=5000)
    assert s.reference.displayLabel() == "Bella"


def testButtonsResetWhenTheSoundEnds(setup, qtbot) -> None:
    s = setup
    s.play()
    s.backend.stream.active = False

    qtbot.waitUntil(lambda: s.preview.playStopButton.text() == "Play", timeout=5000)
    assert s.preview.playStopButton.isEnabled()
    assert s.reference.playStopButton.isEnabled()


def testChangingSelectionStopsPlayback(setup) -> None:
    s = setup
    s.play(1)
    s.profiles.profileList.setCurrentRow(0)

    assert not s.backend.active
    assert s.preview.playStopButton.text() == "Play"


def testDeletingTheVoiceStopsPlayback(setup, monkeypatch) -> None:
    s = setup
    s.play(1)
    monkeypatch.setattr(s.profiles, "confirmDelete", lambda _profile: True)
    s.profiles.deleteButton.click()

    assert not s.backend.active
    assert s.preview.playStopButton.text() == "Play"
    assert not s.preview.playStopButton.isEnabled()


def testRenamingThePlayingVoiceDoesNotStopIt(setup, monkeypatch) -> None:
    s = setup
    s.play(1)
    monkeypatch.setattr(s.profiles, "askName", lambda _title, text="": "Clara")
    s.profiles.renameButton.click()

    assert s.backend.active
    assert s.preview.isPlaying


def testRecordingStopsPlaybackAndPreventsItMeanwhile(setup, qtbot) -> None:
    s = setup
    s.play()
    qtbot.waitUntil(lambda: s.reference.recordButton.isEnabled(), timeout=5000)
    s.reference.onRecordClicked()

    assert s.recorder.isRecording
    assert not s.backend.active
    assert s.preview.playStopButton.text() == "Play"
    assert not s.preview.playStopButton.isEnabled()
    s.reference.onRecordClicked()
    assert s.preview.playStopButton.isEnabled()


def testOnlyOneSectionPlaysAtATime(setup) -> None:
    s = setup
    s.reference.playStopButton.click()
    assert s.backend.active

    s.play()
    assert not s.reference.playback.isPlaying
    s.reference.onStopPlaybackClicked()
    assert s.preview.isPlaying and s.backend.active

    s.reference.playStopButton.click()
    assert len(s.backend.played[-1]) == 24000
    assert s.backend.active
    assert s.preview.playStopButton.text() == "Play"
    assert s.reference.playStopButton.isEnabled()

    s.profiles.profileList.setCurrentRow(0)
    assert s.backend.active  # Changing the saved selection leaves the reference sound alone.


def testAnotherTabTakingOverResetsTheButtons(setup, qtbot) -> None:
    s = setup
    s.play()
    other = PlaybackService(s.backend)
    other.play(s.reference.clip)

    qtbot.waitUntil(lambda: not s.preview.isPlaying, timeout=5000)
    assert s.backend.active
    assert other.isPlaying


def testStoppingWhileLoadingMeansTheVoiceNeverPlays(setup, qtbot, monkeypatch) -> None:
    s = setup
    gate = threading.Event()
    realLoad = savedVoicePreviewService.loadPreview

    def slowLoad(profile):
        gate.wait(5)
        return realLoad(profile)

    monkeypatch.setattr(
        "voiceCloningStudio.ui.voiceCloning.savedVoicePreviewView.loadPreview", slowLoad
    )
    s.profiles.profileList.setCurrentRow(0)
    s.preview.playStopButton.click()
    assert s.preview.playStopButton.isEnabled() and s.preview.playStopButton.text() == "Stop"
    s.preview.playStopButton.click()
    gate.set()
    s.waitLoaded()

    assert s.backend.played == []
    assert s.preview.playStopButton.text() == "Play"


def testMissingFileAndSpeakerFailureAreReported(setup, qtbot) -> None:
    s = setup
    s.profiles.profileList.setCurrentRow(1)
    s.bella.audioPath.unlink()
    s.preview.playStopButton.click()
    qtbot.waitUntil(lambda: len(s.errors) == 1, timeout=5000)
    assert s.preview.playStopButton.text() == "Play"

    s.backend.fail = True
    s.profiles.profileList.setCurrentRow(0)
    s.preview.playStopButton.click()
    qtbot.waitUntil(lambda: len(s.errors) == 2, timeout=5000)
    assert s.errors[1][0] == "Playback Failed"
    assert not s.preview.isActive


def testClosingStopsPlayback(setup) -> None:
    s = setup
    s.play()
    s.tab.shutdown()
    assert not s.backend.active
    assert s.preview.playStopButton.text() == "Play"


@pytest.mark.parametrize(
    ("language", "labels"), [("en", ("Play", "Stop")), ("fr", ("Écouter", "Arrêter"))]
)
def testButtonsSitBesideTheFiveRowListInBothLanguages(setup, qtbot, language, labels) -> None:
    s = setup
    languageService.setLanguage(language, persist=False)
    s.tab.resize(900, 700)
    s.tab.show()
    qtbot.wait(50)
    profiles = s.profiles
    buttons = profiles.previewView

    toggle = buttons.playStopButton
    column = [toggle, profiles.useButton, profiles.renameButton, profiles.deleteButton]
    assert toggle.text() == labels[0]
    assert buttons.x() >= profiles.profileList.geometry().right()

    def positions() -> list[tuple[int, int, int]]:
        return [(b.mapTo(profiles, QPoint(0, 0)).x(), b.width(),
                 b.mapTo(profiles, QPoint(0, 0)).y()) for b in column]

    before = positions()
    assert len({(x, width) for x, width, _y in before}) == 1
    assert [y for _x, _width, y in before] == sorted({y for _x, _width, y in before})
    s.play(1)
    qtbot.wait(50)
    assert toggle.text() == labels[1]
    assert positions() == before
    toggle.click()
    qtbot.wait(50)
    assert toggle.text() == labels[0]
    assert positions() == before
    rows = (profiles.profileList.height() - 2 * profiles.profileList.frameWidth()) / (
        profiles.rowHeight()
    )
    assert rows == pytest.approx(5, abs=0.01)
    assert isinstance(profiles, VoiceProfilesView)
    listBottom = profiles.profileList.geometry().bottom()
    assert profiles.deleteButton.geometry().bottom() <= listBottom
