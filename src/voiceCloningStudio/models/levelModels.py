"""How loud the microphone signal is, in the words the meter shows."""

from __future__ import annotations

from enum import Enum


class LevelZone(Enum):
    silent = "silent"
    tooLow = "tooLow"
    good = "good"
    tooLoud = "tooLoud"
