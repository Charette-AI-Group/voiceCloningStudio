"""Tests for the remembered size of the manual's text."""

from __future__ import annotations

from voiceCloningStudio import appConfig
from voiceCloningStudio.services import manualTextSize, settingsService


def testTheDefaultSizeIsUsedWhenNothingIsSaved() -> None:
    assert manualTextSize.loadTextSize() == appConfig.manualTextSize


def testASavedSizeComesBack() -> None:
    manualTextSize.saveTextSize(17)
    assert manualTextSize.loadTextSize() == 17


def testASizeOutsideTheRangeIsKeptInsideIt() -> None:
    smallest, largest = appConfig.manualTextSizeRange
    manualTextSize.saveTextSize(largest + 50)
    assert manualTextSize.loadTextSize() == largest
    manualTextSize.saveTextSize(smallest - 50)
    assert manualTextSize.loadTextSize() == smallest
    assert manualTextSize.stepped(largest, 1) == largest
    assert manualTextSize.stepped(smallest, -1) == smallest


def testAnUnreadableSavedSizeFallsBackToTheDefault() -> None:
    settingsService.writeValue(manualTextSize.settingsKey, "big")
    assert manualTextSize.loadTextSize() == appConfig.manualTextSize
