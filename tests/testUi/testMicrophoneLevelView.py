"""Tests for the Microphone Level slider and meter."""

from __future__ import annotations

import pytest

from voiceCloningStudio import appConfig
from voiceCloningStudio.models.voiceModels import MicrophoneInfo, MicrophoneList
from voiceCloningStudio.services import languageService
from voiceCloningStudio.services.voiceCloning import inputLevelService
from voiceCloningStudio.services.voiceCloning.levelMonitorService import LevelMonitorService
from voiceCloningStudio.services.voiceCloning.recorderService import RecorderService
from voiceCloningStudio.ui.voiceCloning.referenceVoiceView import ReferenceVoiceView


class FakeStream:
    def start(self) -> None:
        pass

    def stop(self) -> None:
        pass

    def close(self) -> None:
        pass


def openFake(*_args: object) -> FakeStream:
    return FakeStream()


def listOne(_rescan: bool) -> MicrophoneList:
    return MicrophoneList((MicrophoneInfo("Webcam", 1, "Windows WASAPI", True),))


@pytest.fixture
def view(qtbot, fakePlayback):
    reference = ReferenceVoiceView(
        RecorderService(streamFactory=openFake),
        fakePlayback,
        listOne,
        levelMonitor=LevelMonitorService(streamFactory=openFake),
    )
    qtbot.addWidget(reference)
    reference.show()
    qtbot.waitUntil(lambda: reference.levelView.testButton.isEnabled())
    yield reference
    reference.shutdown()


def testLevelSitsDirectlyBelowTheMicrophoneList(view) -> None:
    layout = view.group.layout()
    assert layout.indexOf(view.levelView) == layout.indexOf(view.microphonePicker) + 1
    assert view.levelView.y() > view.microphonePicker.y()


def testSliderSetsTheGainAndIsRemembered(view) -> None:
    level = view.levelView
    assert level.levelSlider.value() == appConfig.microphoneGainDefault
    assert view.recorder.gain == appConfig.microphoneGainDefault / 100
    level.levelSlider.setValue(500)
    assert view.recorder.gain == 5.0
    assert level.monitor.gain == 5.0
    assert level.percentLabel.text() == "500%"
    assert inputLevelService.loadGainPercent() == 500


def testMeterFollowsATestAndRecordingEndsIt(view, qtbot) -> None:
    level = view.levelView
    level.testButton.click()
    assert level.monitor.isRunning
    level.monitor.level.peak = 0.5
    level.onMeterTick()
    assert level.zoneLabel.text() == "Good"
    view.recordButton.click()
    assert not level.monitor.isRunning
    assert not level.testButton.isEnabled()
    view.recorder.level.peak = 0.99
    level.onMeterTick()
    assert level.zoneLabel.text() == "Too Loud"
    view.recordButton.click()
    assert not level.meterTimer.isActive()


def testHidingTheViewClosesTheMicrophone(view) -> None:
    view.levelView.testButton.click()
    view.hide()
    assert not view.levelView.monitor.isRunning


def testRefreshClosesTheMicrophoneFirst(view, qtbot) -> None:
    view.levelView.testButton.click()
    view.microphonePicker.refreshButton.click()
    assert not view.levelView.monitor.isRunning
    qtbot.waitUntil(lambda: view.levelView.testButton.isEnabled())


def testFrenchLabels(view) -> None:
    languageService.setLanguage("fr", persist=False)
    try:
        assert view.levelView.levelLabel.text() == "Ni&veau du micro :"
        assert view.levelView.testButton.text() == "Tester le micro"
    finally:
        languageService.setLanguage("en", persist=False)
