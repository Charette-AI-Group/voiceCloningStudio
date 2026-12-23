"""Tests for the spoken language choice: English, French, or Quebec French."""

from __future__ import annotations

from voiceCloningStudio.services import languageService, settingsService
from voiceCloningStudio.services.voiceCloning import spokenLanguageService


def testWithoutASavedChoiceItIsTheInterfaceLanguage() -> None:
    assert spokenLanguageService.loadSpokenLanguage() == "en"
    languageService.setLanguage(languageService.french, persist=False)
    assert spokenLanguageService.loadSpokenLanguage() == "fr"


def testASavedChoiceComesBack() -> None:
    spokenLanguageService.saveSpokenLanguage(spokenLanguageService.quebecFrench)
    assert spokenLanguageService.loadSpokenLanguage() == "fr-ca"


def testAnUnknownSavedChoiceFallsBackToTheInterfaceLanguage() -> None:
    settingsService.writeValue(spokenLanguageService.spokenLanguageKey, "de")
    assert spokenLanguageService.loadSpokenLanguage() == "en"


def testQuebecFrenchIsFrenchToTheModelsExceptF5() -> None:
    assert spokenLanguageService.engineLanguage("fr-ca") == "fr"
    assert spokenLanguageService.engineLanguage("fr") == "fr"
    assert spokenLanguageService.engineLanguage("en") == "en"
    assert spokenLanguageService.usesQuebecModel("fr-ca", "f5tts")
    assert not spokenLanguageService.usesQuebecModel("fr-ca", "zonos")
    assert not spokenLanguageService.usesQuebecModel("fr", "f5tts")
