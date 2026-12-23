"""Tests for the Spoken Language choice on the Generate tab."""

from __future__ import annotations

import pytest

from voiceCloningStudio.models.voiceModels import DeviceInfo
from voiceCloningStudio.services import languageService
from voiceCloningStudio.services.voiceCloning import spokenLanguageService
from voiceCloningStudio.services.voiceCloning.synthesisService import SynthesisService
from voiceCloningStudio.ui.voiceCloning.generateView import GenerateView


@pytest.fixture
def view(qtbot, fakeEngine, fakePlayback) -> GenerateView:
    service = SynthesisService(fakeEngine, isModelDownloaded=lambda: True, pauseSeconds=0.0)
    generateView = GenerateView(service, fakePlayback)
    qtbot.addWidget(generateView)
    return generateView


def choose(view: GenerateView, spoken: str) -> None:
    index = view.spokenLanguageCombo.findData(spoken)
    view.spokenLanguageCombo.setCurrentIndex(index)
    view.spokenLanguageCombo.activated.emit(index)


def generate(view: GenerateView, qtbot, referenceWav, text: str) -> None:
    view.setReference(referenceWav, "Anna")
    view.setDevice(DeviceInfo("cpu"))
    view.scriptEdit.setPlainText(text)
    view.consentCheck.setChecked(True)
    view.generateButton.click()
    qtbot.waitUntil(lambda: view.worker is None and view.result is not None, timeout=5000)


def testTheChoiceListsEnglishFrenchAndQuebecFrench(view) -> None:
    combo = view.spokenLanguageCombo
    assert [combo.itemText(i) for i in range(combo.count())] == [
        "English", "French", "Quebec French"]
    assert combo.currentData() == "en"
    assert view.spokenLanguageLabel.text() == "Spoken Language:"
    assert not view.spokenNoteLabel.isVisibleTo(view)


def testTheChoiceStartsAsTheInterfaceLanguage(qtbot, fakePlayback) -> None:
    languageService.setLanguage(languageService.french, persist=False)
    view = GenerateView(playback=fakePlayback)
    qtbot.addWidget(view)
    assert view.spokenLanguageCombo.currentData() == "fr"
    assert [view.spokenLanguageCombo.itemText(i) for i in range(3)] == [
        "Anglais", "Français", "Français québécois"]
    assert view.spokenLanguageLabel.text() == "Langue parlée :"


def testQuebecFrenchIsSpokenAndSplitAsFrench(view, qtbot, referenceWav, fakeEngine) -> None:
    choose(view, "fr-ca")

    generate(view, qtbot, referenceWav, "Bonjour. M. Roy est là.")

    # XTTS has no Quebec voice: it is asked for French, and "M." does not end a sentence.
    assert fakeEngine.spoken == [("Bonjour.", "fr", 1.0), ("M. Roy est là.", "fr", 1.0)]


def testFrenchIsStillSentAsFrench(view, qtbot, referenceWav, fakeEngine) -> None:
    choose(view, "fr")
    generate(view, qtbot, referenceWav, "Bonjour.")
    assert fakeEngine.spoken == [("Bonjour.", "fr", 1.0)]


def testTheChoiceIsRemembered(view, qtbot, fakePlayback) -> None:
    choose(view, "fr-ca")
    again = GenerateView(playback=fakePlayback)
    qtbot.addWidget(again)
    assert again.spokenLanguageCombo.currentData() == "fr-ca"


def testChangingOptionsLanguageSwitchesTheSpokenLanguage(view) -> None:
    choose(view, "fr-ca")

    languageService.setLanguage(languageService.french, persist=False)

    assert view.spokenLanguageCombo.currentData() == "fr"
    assert spokenLanguageService.loadSpokenLanguage() == "fr"


def testTheNoteSaysWhenQuebecFrenchSoundsLikeFrench(view) -> None:
    choose(view, "fr-ca")
    assert view.spokenNoteLabel.isVisibleTo(view)
    assert "sounds the same as French" in view.spokenNoteLabel.text()
    assert "voice recording" in view.spokenNoteLabel.text()
    choose(view, "fr")
    assert not view.spokenNoteLabel.isVisibleTo(view)
