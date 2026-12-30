"""Tests for the Microphone Level slider and meter."""

from __future__ import annotations

import pytest

from voiceCloningStudio import appConfig
from voiceCloningStudio.models.voiceModels import MicrophoneInfo, MicrophoneList
from voiceCloningStudio.services import languageService, settingsService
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
    slider = level.levelSlider
    assert (slider.minimum(), slider.maximum(), slider.singleStep()) == (-12, 36, 1)
    assert slider.value() * appConfig.microphoneGainStepDb == 9.5
    assert level.valueLabel.text() == "+9.5 dB"
    assert view.recorder.gain == pytest.approx(10 ** (9.5 / 20))

    slider.setValue(slider.value() + slider.singleStep())
    assert level.valueLabel.text() == "+10 dB"
    assert inputLevelService.loadGainDb() == 10.0

    slider.setValue(0)
    assert view.recorder.gain == 1.0
    assert level.monitor.gain == 1.0
    assert level.valueLabel.text() == "0 dB"

    slider.setValue(-6)
    assert view.recorder.gain == pytest.approx(10 ** (-3 / 20))
    assert level.monitor.gain == pytest.approx(view.recorder.gain)
    assert level.valueLabel.text() == "-3 dB"
    assert inputLevelService.loadGainDb() == -3.0


def testLevelLabelKeepsItsWidth(view, qtbot) -> None:
    level = view.levelView
    sizes = set()
    for language in ("en", "fr"):
        languageService.setLanguage(language, persist=False)
        level.valueLabel.ensurePolished()
        for position in range(level.levelSlider.minimum(), level.levelSlider.maximum() + 1):
            level.levelSlider.setValue(position)
            sizes.add((level.valueLabel.width(), level.levelSlider.width()))
            needed = level.valueLabel.fontMetrics().horizontalAdvance(level.valueLabel.text())
            assert needed <= level.valueLabel.width()
    assert len(sizes) == 1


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
        assert view.levelView.valueLabel.text() == "+9,5 dB"
        assert "0 dB" in view.levelView.levelSlider.toolTip()
    finally:
        languageService.setLanguage("en", persist=False)
    assert view.levelView.valueLabel.text() == "+9.5 dB"
    assert "0 dB means no change" in view.levelView.levelSlider.toolTip()


def testSliderShowsAnOldSavedPercentage(qtbot, fakePlayback) -> None:
    settingsService.writeValue(inputLevelService.legacyGainKey, 679)
    reference = ReferenceVoiceView(
        RecorderService(streamFactory=openFake),
        fakePlayback,
        listOne,
        levelMonitor=LevelMonitorService(streamFactory=openFake),
    )
    qtbot.addWidget(reference)
    try:
        assert reference.levelView.valueLabel.text() == "+16.5 dB"
        assert reference.recorder.gain == pytest.approx(10 ** (16.5 / 20))
        slider = reference.levelView.levelSlider
        slider.triggerAction(slider.SliderAction.SliderSingleStepSub)
        assert reference.levelView.valueLabel.text() == "+16 dB"
    finally:
        reference.shutdown()
