"""Tests for the microphone gain, the meter scale, and the remembered level."""

from __future__ import annotations

import numpy as np
import pytest

from voiceCloningStudio import appConfig
from voiceCloningStudio.models.levelModels import LevelZone
from voiceCloningStudio.services import settingsService
from voiceCloningStudio.services.voiceCloning import inputLevelService
from voiceCloningStudio.services.voiceCloning.levelMonitorService import LevelMonitorService
from voiceCloningStudio.services.voiceCloning.recorderService import (
    RecorderService,
    RecordingError,
)


class FakeStream:
    def __init__(self) -> None:
        self.closed = False

    def start(self) -> None:
        pass

    def stop(self) -> None:
        pass

    def close(self) -> None:
        self.closed = True


def block(value: float) -> np.ndarray:
    return np.full((64, 1), value, dtype=np.float32)


def testGainMakesQuietSoundLouder() -> None:
    boosted = inputLevelService.applyGain(np.array([0.1, -0.05], dtype=np.float32), 3.0)
    assert boosted == pytest.approx([0.3, -0.15])


def testLoudPeaksStayBelowFullScaleAndKeepTheirOrder() -> None:
    samples = np.array([0.1, 0.2, 0.3, 0.5, 1.0, -1.0], dtype=np.float32)
    boosted = inputLevelService.applyGain(samples, 8.0)
    assert np.abs(boosted).max() <= 1.0
    assert np.all(np.diff(boosted[:5]) >= 0)
    assert boosted[5] < 0
    assert samples[0] == pytest.approx(0.1)  # The input is left alone.


def testNoLimiterAtOrBelowOneHundredPercent() -> None:
    samples = np.array([0.9, -0.9], dtype=np.float32)
    assert inputLevelService.applyGain(samples, 1.0) == pytest.approx([0.9, -0.9])


def testMeterScaleAndZones() -> None:
    assert inputLevelService.meterFraction(appConfig.meterFloorDecibels) == 0.0
    assert inputLevelService.meterFraction(0.0) == 1.0
    assert inputLevelService.meterFraction(-30.0) == pytest.approx(0.5)
    assert inputLevelService.toDecibels(0.0) == appConfig.meterFloorDecibels
    assert inputLevelService.toDecibels(0.5) == pytest.approx(-6.02, abs=0.01)
    assert inputLevelService.levelZone(-50) is LevelZone.silent
    assert inputLevelService.levelZone(-20) is LevelZone.tooLow
    assert inputLevelService.levelZone(-6) is LevelZone.good
    assert inputLevelService.levelZone(-1) is LevelZone.tooLoud


def testMeterHoldsThePeakThenLetsItFall() -> None:
    ballistics = inputLevelService.MeterBallistics()
    ballistics.update(1.0)
    for _ in range(ballistics.holdTicks):
        ballistics.update(0.0)
    assert ballistics.held == 0.0
    assert ballistics.level < 0.0
    ballistics.update(0.0)
    assert ballistics.held < 0.0


def testLevelIsRememberedAndKeptInRange() -> None:
    assert inputLevelService.loadGainDb() == appConfig.microphoneGainDefaultDb == 9.5
    inputLevelService.saveGainDb(-3.0)
    assert inputLevelService.loadGainDb() == -3.0
    inputLevelService.saveGainDb(30)
    assert inputLevelService.loadGainDb() == 18.0
    inputLevelService.saveGainDb(-30)
    assert inputLevelService.loadGainDb() == -6.0
    inputLevelService.saveGainDb(4.6)
    assert inputLevelService.loadGainDb() == 4.5


@pytest.mark.parametrize(
    ("percent", "expected"),
    [
        (50, -6.0),
        (100, 0.0),
        (200, 6.0),
        (300, 9.5),
        (679, 16.5),
        (800, 18.0),
        (10, -6.0),
        (0, -6.0),
        (5000, 18.0),
    ],
)
def testOldPercentSettingIsConvertedToDecibels(percent, expected) -> None:
    settingsService.writeValue(inputLevelService.legacyGainKey, percent)
    assert inputLevelService.loadGainDb() == expected
    assert settingsService.openSettings().contains(inputLevelService.gainKey)
    assert inputLevelService.loadGainDb() == expected
    inputLevelService.saveGainDb(-1.5)
    assert inputLevelService.loadGainDb() == -1.5


@pytest.mark.parametrize("saved", ["bad", "nan", "inf"])
def testUnreadableLevelUsesTheDefault(saved) -> None:
    settingsService.writeValue(inputLevelService.legacyGainKey, saved)
    assert inputLevelService.loadGainDb() == appConfig.microphoneGainDefaultDb
    settingsService.writeValue(inputLevelService.gainKey, saved)
    assert inputLevelService.loadGainDb() == appConfig.microphoneGainDefaultDb


def testDecibelsBecomeTheMatchingGain() -> None:
    assert inputLevelService.dbToGain(0) == 1.0
    assert inputLevelService.dbToGain(20) == pytest.approx(10.0)
    assert inputLevelService.dbToGain(-6) == pytest.approx(0.501187, abs=0.00001)


def testRecordingIsSavedWithTheGain() -> None:
    recorder = RecorderService(streamFactory=lambda *_: FakeStream())
    recorder.gain = 3.0
    recorder.start()
    recorder.onAudio(block(0.1), 64, None, None)
    assert recorder.level.take() == pytest.approx(0.3)
    assert recorder.stop().samples == pytest.approx(np.full(64, 0.3))


def testMonitorShowsTheLevelAndClosesTheMicrophone() -> None:
    stream = FakeStream()
    monitor = LevelMonitorService(streamFactory=lambda *_: stream)
    monitor.gain = 2.0
    monitor.start()
    monitor.onAudio(block(0.2), 64, None, None)
    assert monitor.level.take() == pytest.approx(0.4)
    monitor.stop()
    assert stream.closed
    assert not monitor.isRunning


def testMonitorSaysWhenTheMicrophoneCannotOpen() -> None:
    def fail(*_args: object) -> None:
        raise OSError("busy")

    with pytest.raises(RecordingError):
        LevelMonitorService(streamFactory=fail).start()
