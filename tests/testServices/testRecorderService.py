"""Tests for microphone recording, with a stand-in for the audio stream."""

from __future__ import annotations

import numpy as np
import pytest

from voiceCloningStudio.models.voiceModels import MicrophoneInfo
from voiceCloningStudio.services.voiceCloning.recorderService import (
    RecorderService,
    RecordingError,
)


class FakeStream:
    def __init__(self, sampleRate: int, callback, microphone=None) -> None:
        self.callback = callback
        self.microphone = microphone
        self.started = False
        self.closed = False

    def start(self) -> None:
        self.started = True

    def stop(self) -> None:
        pass

    def close(self) -> None:
        self.closed = True


def testRecordsBlocksIntoOneClip() -> None:
    streams: list[FakeStream] = []

    def factory(sampleRate, callback, microphone):
        streams.append(FakeStream(sampleRate, callback, microphone))
        return streams[-1]

    recorder = RecorderService(sampleRate=1000, streamFactory=factory)
    recorder.start()
    assert recorder.isRecording and streams[0].started

    block = np.full((500, 1), 0.1, dtype=np.float32)
    streams[0].callback(block, 500, None, None)
    streams[0].callback(block, 500, None, None)
    assert recorder.elapsedSeconds == pytest.approx(1.0)

    clip = recorder.stop()
    assert not recorder.isRecording
    assert streams[0].closed
    assert len(clip.samples) == 1000
    assert clip.sampleRate == 1000


def testAMissingMicrophoneIsExplained() -> None:
    def factory(sampleRate, callback, microphone):
        raise OSError("No Default Input Device Available")

    recorder = RecorderService(streamFactory=factory)

    with pytest.raises(RecordingError, match="microphone"):
        recorder.start()
    assert not recorder.isRecording


def testStoppingWithoutRecordingGivesAnEmptyClip() -> None:
    assert RecorderService().stop().durationSeconds == 0


def testRecordsFromTheChosenMicrophone() -> None:
    streams: list[FakeStream] = []

    def factory(sampleRate, callback, microphone):
        streams.append(FakeStream(sampleRate, callback, microphone))
        return streams[-1]

    headset = MicrophoneInfo("Headset Microphone (USB Audio)", 4, "Windows WASAPI")
    recorder = RecorderService(streamFactory=factory)

    recorder.start(headset)
    recorder.stop()
    recorder.start()

    assert streams[0].microphone == headset
    assert streams[1].microphone is None
