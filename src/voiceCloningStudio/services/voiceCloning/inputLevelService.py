"""The microphone level: the gain put on the captured sound, and how loud it is.

The gain is applied by the app to what it records; the Windows microphone
volume is never changed.
"""

from __future__ import annotations

import math
import threading

import numpy as np

from voiceCloningStudio import appConfig
from voiceCloningStudio.models.levelModels import LevelZone
from voiceCloningStudio.services import settingsService

gainKey = "recording/microphoneGainDb"
legacyGainKey = "recording/microphoneGain"  # Former setting, in percent.
# Boosted sound above this is bent towards full scale instead of being cut off.
limiterThreshold = 0.7


def clampGainDb(decibels: float) -> float:
    """Within the slider's range, at the nearest 0.5 dB."""
    low, high = appConfig.microphoneGainRangeDb
    step = appConfig.microphoneGainStepDb
    decibels = min(max(decibels, low), high)
    steps = math.floor(abs(decibels) / step + 0.5)
    if steps == 0:
        return 0.0
    return min(max(math.copysign(steps * step, decibels), low), high)


def percentToDb(percent: float) -> float:
    low, high = appConfig.microphoneGainRangeDb
    if percent <= 0:
        return low
    return clampGainDb(20.0 * math.log10(percent / 100.0))


def dbToGain(decibels: float) -> float:
    return 10.0 ** (decibels / 20.0)


def loadGainDb() -> float:
    """The level chosen last time, or the default; an old percentage is converted."""
    settings = settingsService.openSettings()
    if settings.contains(gainKey):
        try:
            value = float(settings.value(gainKey))
            if math.isfinite(value):
                return clampGainDb(value)
        except (TypeError, ValueError, OverflowError):
            pass
    if settings.contains(legacyGainKey):
        try:
            percent = float(settings.value(legacyGainKey))
            if math.isfinite(percent):
                decibels = percentToDb(percent)
                saveGainDb(decibels)
                return decibels
        except (TypeError, ValueError, OverflowError):
            pass
    return appConfig.microphoneGainDefaultDb


def saveGainDb(decibels: float) -> None:
    settingsService.writeValue(gainKey, clampGainDb(decibels))


def applyGain(samples: np.ndarray, gain: float) -> np.ndarray:
    """A new array, amplified; loud peaks are soft limited so they stay below full scale."""
    boosted = np.array(samples, dtype=np.float32) * np.float32(gain)
    if gain <= 1.0:
        return boosted
    magnitude = np.abs(boosted)
    loud = magnitude > limiterThreshold
    if loud.any():
        room = 1.0 - limiterThreshold
        bent = limiterThreshold + room * np.tanh((magnitude[loud] - limiterThreshold) / room)
        boosted[loud] = np.sign(boosted[loud]) * bent
    return boosted


def toDecibels(level: float) -> float:
    """Full scale is 0 dB; silence is the bottom of the meter."""
    if level <= 0:
        return appConfig.meterFloorDecibels
    return max(20.0 * math.log10(level), appConfig.meterFloorDecibels)


def meterFraction(decibels: float) -> float:
    """Where a level sits on the meter, from 0 (left) to 1 (right)."""
    floor = appConfig.meterFloorDecibels
    return min(max((decibels - floor) / -floor, 0.0), 1.0)


def levelZone(decibels: float) -> LevelZone:
    lowGood, highGood = appConfig.goodLevelDecibels
    if decibels < appConfig.silenceDecibels:
        return LevelZone.silent
    if decibels < lowGood:
        return LevelZone.tooLow
    if decibels <= highGood:
        return LevelZone.good
    return LevelZone.tooLoud


class PeakTracker:
    """The loudest sample since last asked; written by the audio thread."""

    def __init__(self) -> None:
        self.peak = 0.0
        self.lock = threading.Lock()

    def add(self, samples: np.ndarray) -> None:
        if not samples.size:
            return
        loudest = float(np.abs(samples).max())
        with self.lock:
            self.peak = max(self.peak, loudest)

    def take(self) -> float:
        with self.lock:
            peak, self.peak = self.peak, 0.0
        return peak


class MeterBallistics:
    """Makes the meter readable: it rises at once, falls slowly, and holds the peak."""

    fallPerTick = 1.5
    holdTicks = 30

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.level = appConfig.meterFloorDecibels
        self.held = appConfig.meterFloorDecibels
        self.heldFor = 0

    def update(self, peak: float) -> None:
        decibels = toDecibels(peak)
        self.level = max(decibels, self.level - self.fallPerTick)
        self.heldFor += 1
        if decibels >= self.held or self.heldFor > self.holdTicks:
            self.held = max(decibels, self.level)
            self.heldFor = 0
