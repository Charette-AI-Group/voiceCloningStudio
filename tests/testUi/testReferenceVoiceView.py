"""Tests for loading, recording, and playing the reference clip."""

from __future__ import annotations

import pytest

from voiceCloningStudio import appConfig
from voiceCloningStudio.services.voiceCloning.inputLevelService import PeakTracker
from voiceCloningStudio.services.voiceCloning.recorderService import RecordingError
from voiceCloningStudio.ui.voiceCloning.referenceVoiceView import ReferenceVoiceView


class FakeRecorder:
    def __init__(self, clip=None, failure: Exception | None = None) -> None:
        self.clip = clip
        self.failure = failure
        self.isRecording = False
        self.elapsedSeconds = 0.0
        self.microphones: list = []
        self.level = PeakTracker()

    def start(self, microphone=None) -> None:
        if self.failure is not None:
            raise self.failure
        self.microphones.append(microphone)
        self.isRecording = True

    def stop(self):
        self.isRecording = False
        return self.clip


@pytest.fixture
def makeView(qtbot, fakePlayback):
    def make(recorder: FakeRecorder | None = None) -> ReferenceVoiceView:
        view = ReferenceVoiceView(recorder or FakeRecorder(), fakePlayback)
        qtbot.addWidget(view)
        picker = view.microphonePicker
        qtbot.waitUntil(lambda: picker.hasLoaded and not picker.isScanning, timeout=5000)
        return view

    return make


def testLoadingAFileMakesItTheReference(makeView, qtbot, referenceWav, monkeypatch) -> None:
    view = makeView()
    monkeypatch.setattr(view, "askOpenPath", lambda: referenceWav)

    loaded: list[str] = []
    view.audioFileLoaded.connect(loaded.append)

    with qtbot.waitSignal(view.referenceReady, timeout=5000) as blocker:
        view.loadAudioFile()

    path, label = blocker.args
    assert loaded == ["reference.wav"]
    assert label == "reference.wav"
    assert path == appConfig.workingReferenceFile
    assert path.is_file()
    assert view.playStopButton.isEnabled()
    assert "0:08" in view.clipInfoLabel.text()


def testAnUnreadableFileGoesToTheErrorSignal(makeView, qtbot, tmp_path, monkeypatch) -> None:
    view = makeView()
    monkeypatch.setattr(view, "askOpenPath", lambda: tmp_path / "missing.wav")

    with qtbot.waitSignal(view.errorMessage, timeout=5000) as blocker:
        view.loadAudioFile()

    assert blocker.args[0] == "Could Not Load Audio"


def testRecordingBecomesTheReference(makeView, qtbot, toneClip) -> None:
    view = makeView(FakeRecorder(clip=toneClip(8.0)))

    with qtbot.waitSignal(view.recordingChanged) as started:
        view.recordButton.click()
    assert started.args == [True]
    assert view.recordButton.text() == "Stop Recording"

    with qtbot.waitSignal(view.referenceReady, timeout=5000) as blocker:
        view.recordButton.click()

    assert blocker.args[1] == "Microphone Recording"
    assert view.recordButton.text() == "Record"


def testATooShortRecordingIsNotUsed(makeView, qtbot, toneClip) -> None:
    view = makeView(FakeRecorder(clip=toneClip(0.3)))
    view.recordButton.click()

    with qtbot.waitSignal(view.statusMessage) as blocker:
        view.recordButton.click()

    assert "too short" in blocker.args[0]
    assert view.clip is None


def testAMicrophoneFailureGoesToTheErrorSignal(makeView, qtbot) -> None:
    view = makeView(FakeRecorder(failure=RecordingError("Could not open the microphone.")))

    with qtbot.waitSignal(view.errorMessage) as blocker:
        view.recordButton.click()

    assert blocker.args[0] == "Recording Failed"
    assert view.recordButton.text() == "Record"


def testPlayUsesTheSpeakers(makeView, toneClip, fakePlayback) -> None:
    view = makeView()
    view.clip = toneClip(1.0)
    view.updateButtons()

    view.playStopButton.click()

    assert fakePlayback.played == [view.clip]


def testRecordingUsesTheChosenMicrophone(makeView, toneClip) -> None:
    recorder = FakeRecorder(clip=toneClip(8.0))
    view = makeView(recorder)
    combo = view.microphonePicker.microphoneCombo
    combo.setCurrentIndex(combo.findText("Headset Microphone (USB Audio)"))

    view.recordButton.click()

    assert recorder.microphones[0].name == "Headset Microphone (USB Audio)"
    assert recorder.microphones[0].hostApi == "Windows WASAPI"
    assert not view.microphonePicker.refreshButton.isEnabled()
    view.recordButton.click()
    assert view.microphonePicker.refreshButton.isEnabled()


def testRecordWaitsForAMicrophone(qtbot, fakePlayback, fakeSoundDevice) -> None:
    fakeSoundDevice.devices = []
    view = ReferenceVoiceView(FakeRecorder(), fakePlayback)
    qtbot.addWidget(view)

    with qtbot.waitSignal(view.statusMessage, timeout=5000) as blocker:
        pass
    qtbot.waitUntil(lambda: not view.microphonePicker.isScanning, timeout=5000)
    view.shutdown()

    assert "No microphone found" in blocker.args[0]
    assert not view.recordButton.isEnabled()


def testLoadingWaitsWhileRecording(makeView, monkeypatch, toneClip) -> None:
    view = makeView(FakeRecorder(clip=toneClip(8.0)))
    asked: list[str] = []
    monkeypatch.setattr(view, "askOpenPath", lambda: asked.append("open"))

    view.recordButton.click()
    view.loadAudioFile()

    assert asked == []
