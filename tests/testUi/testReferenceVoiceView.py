"""Tests for loading, recording, and playing the reference clip."""

from __future__ import annotations

import pytest

from voiceCloningStudio import appConfig
from voiceCloningStudio.services.voiceCloning.recorderService import RecordingError
from voiceCloningStudio.ui.voiceCloning.referenceVoiceView import ReferenceVoiceView


class FakeRecorder:
    def __init__(self, clip=None, failure: Exception | None = None) -> None:
        self.clip = clip
        self.failure = failure
        self.isRecording = False
        self.elapsedSeconds = 0.0

    def start(self) -> None:
        if self.failure is not None:
            raise self.failure
        self.isRecording = True

    def stop(self):
        self.isRecording = False
        return self.clip


@pytest.fixture
def makeView(qtbot, fakePlayback):
    def make(recorder: FakeRecorder | None = None) -> ReferenceVoiceView:
        view = ReferenceVoiceView(recorder or FakeRecorder(), fakePlayback)
        qtbot.addWidget(view)
        return view

    return make


def testLoadingAFileMakesItTheReference(makeView, qtbot, referenceWav, monkeypatch) -> None:
    view = makeView()
    monkeypatch.setattr(view, "askOpenPath", lambda: referenceWav)

    with qtbot.waitSignal(view.referenceReady, timeout=5000) as blocker:
        view.loadButton.click()

    path, label = blocker.args
    assert label == "reference.wav"
    assert path == appConfig.workingReferenceFile
    assert path.is_file()
    assert view.playButton.isEnabled()
    assert "0:08" in view.clipInfoLabel.text()


def testAnUnreadableFileGoesToTheErrorSignal(makeView, qtbot, tmp_path, monkeypatch) -> None:
    view = makeView()
    monkeypatch.setattr(view, "askOpenPath", lambda: tmp_path / "missing.wav")

    with qtbot.waitSignal(view.errorMessage, timeout=5000) as blocker:
        view.loadButton.click()

    assert blocker.args[0] == "Could Not Load Audio"


def testRecordingBecomesTheReference(makeView, qtbot, toneClip) -> None:
    view = makeView(FakeRecorder(clip=toneClip(8.0)))

    view.recordButton.click()
    assert view.recordButton.text() == "Stop Recording"
    assert not view.loadButton.isEnabled()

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

    view.playButton.click()

    assert fakePlayback.played == [view.clip]
