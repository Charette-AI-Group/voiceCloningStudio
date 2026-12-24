"""A horizontal VU meter with yellow (low), green (good), and red (loud) areas."""

from __future__ import annotations

from PySide6.QtCore import QRectF, QSize
from PySide6.QtGui import QColor, QPainter, QPaintEvent
from PySide6.QtWidgets import QSizePolicy, QWidget

from voiceCloningStudio import appConfig
from voiceCloningStudio.services.voiceCloning.inputLevelService import (
    MeterBallistics,
    meterFraction,
)

lowColour = QColor("#d9a21f")
goodColour = QColor("#2e9e4f")
loudColour = QColor("#d64545")
# The areas stay faintly visible when no sound reaches them.
dimAlpha = 60


def meterZones() -> list[tuple[float, float, QColor]]:
    """(start, end, colour) of each area, as fractions of the meter's width."""
    lowGood, highGood = appConfig.goodLevelDecibels
    good = meterFraction(lowGood)
    loud = meterFraction(highGood)
    return [(0.0, good, lowColour), (good, loud, goodColour), (loud, 1.0, loudColour)]


class LevelMeter(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.ballistics = MeterBallistics()
        self.setMinimumHeight(16)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def sizeHint(self) -> QSize:
        return QSize(240, 16)

    def showPeak(self, peak: float) -> None:
        self.ballistics.update(peak)
        self.update()

    def reset(self) -> None:
        self.ballistics.reset()
        self.update()

    def paintEvent(self, _event: QPaintEvent) -> None:
        painter = QPainter(self)
        width, height = float(self.width()), float(self.height())
        filled = meterFraction(self.ballistics.level)
        for start, end, colour in meterZones():
            dim = QColor(colour)
            dim.setAlpha(dimAlpha)
            painter.fillRect(QRectF(start * width, 0, (end - start) * width, height), dim)
            if filled > start:
                lit = (min(filled, end) - start) * width
                painter.fillRect(QRectF(start * width, 0, lit, height), colour)
        held = meterFraction(self.ballistics.held)
        if held > 0:
            x = min(held * width, width - 3)
            painter.fillRect(QRectF(x, 0, 3, height), self.palette().windowText().color())
