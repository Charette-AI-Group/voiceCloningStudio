"""Tests for the interface language: lookup, switching, and remembering it."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QCoreApplication

from voiceCloningStudio.services import languageService, stringTable
from voiceCloningStudio.services.languageService import tr


def testEveryStringHasBothLanguages() -> None:
    for key, (englishText, frenchText) in stringTable.strings.items():
        assert englishText.strip(), key
        assert frenchText.strip(), key


def testPlaceholdersMatchBetweenLanguages() -> None:
    """A {name} in one language and not the other would crash or lose information."""
    import string

    def fields(text: str) -> set[str]:
        return {name for _, name, _, _ in string.Formatter().parse(text) if name}

    for key, (englishText, frenchText) in stringTable.strings.items():
        assert fields(englishText) == fields(frenchText), key


def testLookupFollowsTheCurrentLanguage() -> None:
    assert tr("tabVoice") == "Voice"
    languageService.setLanguage(languageService.french, persist=False)
    assert tr("tabVoice") == "Voix"
    assert tr("voiceSelected", label="Anna") == "Voix : Anna"


def testSwitchingAnnouncesTheNewLanguageOnce(qtbot) -> None:
    with qtbot.waitSignal(languageService.notifier.languageChanged) as blocker:
        languageService.setLanguage(languageService.french, persist=False)
    assert blocker.args == ["fr"]

    with qtbot.assertNotEmitted(languageService.notifier.languageChanged):
        languageService.setLanguage(languageService.french, persist=False)


def testTheChoiceIsSavedAndLoaded() -> None:
    languageService.setLanguage(languageService.french)

    assert languageService.loadLanguage() == languageService.french


def testFirstRunFollowsWindows(monkeypatch) -> None:
    monkeypatch.setattr(languageService, "systemDefaultLanguage", lambda: "fr")

    assert languageService.loadLanguage() == "fr"


def testAnUnknownLanguageIsRefused() -> None:
    with pytest.raises(ValueError):
        languageService.setLanguage("de")


def testQtsOwnButtonsAreTranslatedToo() -> None:
    languageService.setLanguage(languageService.french, persist=False)
    assert QCoreApplication.translate("QPlatformTheme", "Cancel") == "Annuler"

    languageService.setLanguage(languageService.english, persist=False)
    assert QCoreApplication.translate("QPlatformTheme", "Cancel") == "Cancel"
