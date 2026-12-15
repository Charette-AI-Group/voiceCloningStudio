"""Tests for the microphone list and its Refresh button."""

from __future__ import annotations

import pytest

from voiceCloningStudio.services import languageService
from voiceCloningStudio.services.voiceCloning import microphoneService
from voiceCloningStudio.ui.voiceCloning.microphonePickerView import MicrophonePickerView

webcam = "Microphone (HD Pro Webcam C920)"
headset = "Headset Microphone (USB Audio)"


@pytest.fixture
def makePicker(qtbot):
    def make() -> MicrophonePickerView:
        picker = MicrophonePickerView()
        qtbot.addWidget(picker)
        qtbot.waitUntil(lambda: picker.hasLoaded and not picker.isScanning, timeout=5000)
        return picker

    return make


def comboItems(picker: MicrophonePickerView) -> list[str]:
    combo = picker.microphoneCombo
    return [combo.itemText(i) for i in range(combo.count())]


def testListsTheSystemDefaultThenEachMicrophone(makePicker) -> None:
    picker = makePicker()

    assert comboItems(picker) == [f"System Default ({webcam})", webcam, headset]
    assert picker.isReady
    assert picker.currentMicrophone() is None
    assert picker.microphoneLabel.text() == "&Microphone:"
    assert picker.refreshButton.text() == "Refresh"


def testTheChosenMicrophoneIsUsedAndRemembered(makePicker) -> None:
    picker = makePicker()

    picker.microphoneCombo.setCurrentIndex(2)
    picker.microphoneCombo.activated.emit(2)

    assert picker.currentMicrophone().name == headset
    assert microphoneService.loadPreferredName() == headset
    assert makePicker().currentMicrophone().name == headset


def testRefreshFindsANewMicrophoneAndKeepsTheChoice(makePicker, qtbot, fakeSoundDevice) -> None:
    microphoneService.savePreferredName(headset)
    picker = makePicker()
    fakeSoundDevice.devices.append({"name": "Yeti Stereo Microphone", "hostapi": 1,
                                    "max_input_channels": 2})

    with qtbot.waitSignal(picker.statusMessage, timeout=5000,
                          check_params_cb=lambda text: "found" in text) as blocker:
        picker.refreshButton.click()

    assert blocker.args == ["Microphones found: 3."]
    assert fakeSoundDevice.restarts == 1
    assert "Yeti Stereo Microphone" in comboItems(picker)
    assert picker.currentMicrophone().name == headset


def testAMissingMicrophoneFallsBackToTheDefault(qtbot) -> None:
    microphoneService.savePreferredName("Old USB Microphone")
    picker = MicrophonePickerView()
    qtbot.addWidget(picker)

    with qtbot.waitSignal(picker.statusMessage, timeout=5000) as blocker:
        pass

    assert "Old USB Microphone" in blocker.args[0]
    assert picker.currentMicrophone() is None
    assert picker.microphoneCombo.currentIndex() == 0
    # Kept, so it is chosen again once plugged back in.
    assert microphoneService.loadPreferredName() == "Old USB Microphone"


def testNoMicrophoneDisablesTheList(qtbot, fakeSoundDevice) -> None:
    fakeSoundDevice.devices = []
    picker = MicrophonePickerView()
    qtbot.addWidget(picker)

    with qtbot.waitSignal(picker.statusMessage, timeout=5000) as blocker:
        pass

    assert "No microphone found" in blocker.args[0]
    assert comboItems(picker) == ["No Microphone Found"]
    assert not picker.microphoneCombo.isEnabled()
    assert picker.refreshButton.isEnabled()
    assert not picker.isReady


def testNoRefreshWhileRecording(makePicker, fakeSoundDevice) -> None:
    picker = makePicker()

    picker.setRecording(True)

    assert not picker.refreshButton.isEnabled()
    assert not picker.microphoneCombo.isEnabled()
    picker.refresh()
    assert fakeSoundDevice.restarts == 0
    picker.setRecording(False)
    assert picker.refreshButton.isEnabled()


def testAListingFailureGoesToTheErrorSignal(qtbot, fakeSoundDevice) -> None:
    fakeSoundDevice.failWith = OSError("PortAudio is unhappy")
    picker = MicrophonePickerView()
    qtbot.addWidget(picker)

    with qtbot.waitSignal(picker.errorMessage, timeout=5000) as blocker:
        pass

    assert blocker.args[0] == "Could Not List Microphones"
    assert "PortAudio is unhappy" in blocker.args[1]


def testSwitchingToFrenchRetranslatesIt(makePicker) -> None:
    picker = makePicker()
    picker.microphoneCombo.setCurrentIndex(1)

    languageService.setLanguage(languageService.french, persist=False)

    assert picker.microphoneLabel.text() == "&Micro :"
    assert picker.refreshButton.text() == "Actualiser"
    assert comboItems(picker)[0] == f"Par défaut du système ({webcam})"
    assert picker.currentMicrophone().name == webcam
