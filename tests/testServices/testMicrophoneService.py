"""Tests for listing microphones, with a stand-in for sounddevice (see conftest)."""

from __future__ import annotations

import pytest

from voiceCloningStudio.services.voiceCloning import microphoneService
from voiceCloningStudio.services.voiceCloning.microphoneService import (
    MicrophoneError,
    listMicrophones,
)

webcam = "Microphone (HD Pro Webcam C920)"
headset = "Headset Microphone (USB Audio)"


def testListsEachMicrophoneOnceFromWasapi() -> None:
    microphones = listMicrophones()

    assert [mic.name for mic in microphones.microphones] == [webcam, headset]
    assert [mic.index for mic in microphones.microphones] == [3, 4]
    assert {mic.hostApi for mic in microphones.microphones} == {"Windows WASAPI"}
    assert microphones.defaultMicrophone is not None
    assert microphones.defaultMicrophone.name == webcam


def testFallsBackToMmeWithoutItsSoundMapper(fakeSoundDevice) -> None:
    fakeSoundDevice.devices = fakeSoundDevice.devices[:3]

    microphones = listMicrophones()

    assert [(mic.name, mic.index, mic.hostApi) for mic in microphones.microphones] == [
        (webcam, 1, "MME")
    ]


def testTheSameNameTwiceIsListedOnce(fakeSoundDevice) -> None:
    fakeSoundDevice.devices.append(dict(fakeSoundDevice.devices[4]))

    assert [mic.name for mic in listMicrophones().microphones] == [webcam, headset]


def testNoInputsMeansAnEmptyList(fakeSoundDevice) -> None:
    fakeSoundDevice.devices = [fakeSoundDevice.devices[2]]

    microphones = listMicrophones()

    assert microphones.microphones == ()
    assert microphones.defaultMicrophone is None


def testOnlyARescanRestartsTheAudioSystem(fakeSoundDevice) -> None:
    listMicrophones()
    assert fakeSoundDevice.restarts == 0

    fakeSoundDevice.devices.append({"name": "Yeti Stereo Microphone", "hostapi": 1,
                                    "max_input_channels": 2})
    microphones = listMicrophones(rescan=True)

    assert fakeSoundDevice.restarts == 1
    assert fakeSoundDevice.stopCount == 1
    assert microphones.find("Yeti Stereo Microphone") is not None


def testAFailureIsExplained(fakeSoundDevice) -> None:
    fakeSoundDevice.failWith = OSError("PortAudio is unhappy")

    with pytest.raises(MicrophoneError, match="microphones") as caught:
        listMicrophones()
    assert "PortAudio is unhappy" in str(caught.value)


def testTheChoiceIsRememberedByName() -> None:
    assert microphoneService.loadPreferredName() == ""

    microphoneService.savePreferredName(headset)

    assert microphoneService.loadPreferredName() == headset
