"""Tests for the Generate tab, with a stand-in engine and speakers."""

from __future__ import annotations

import threading

import pytest

from voiceCloningStudio.models.voiceModels import DeviceInfo
from voiceCloningStudio.services import languageService
from voiceCloningStudio.services.voiceCloning.synthesisService import SynthesisService
from voiceCloningStudio.ui.voiceCloning.generateView import GenerateView


@pytest.fixture
def view(qtbot, fakeEngine, fakePlayback) -> GenerateView:
    service = SynthesisService(fakeEngine, isModelDownloaded=lambda: True, pauseSeconds=0.0)
    generateView = GenerateView(service, fakePlayback)
    qtbot.addWidget(generateView)
    return generateView


def readyToGenerate(view: GenerateView, referenceWav, text: str = "Hello. World.") -> None:
    view.setReference(referenceWav, "Anna")
    view.setDevice(DeviceInfo("cpu"))
    view.scriptEdit.setPlainText(text)
    view.consentCheck.setChecked(True)


def testGenerateWaitsForConsent(view) -> None:
    assert not view.generateButton.isEnabled()
    view.consentCheck.setChecked(True)
    assert view.generateButton.isEnabled()


def testThereIsNoSeparateLanguagePicker(view) -> None:
    """The voice speaks the interface language; Options > Language sets both."""
    assert not hasattr(view, "languageCombo")
    assert "English" in view.languageLabel.text()
    assert view.speedSpin.value() == 1.0


def testGenerationSpeaksTheInterfaceLanguage(view, qtbot, referenceWav, fakeEngine) -> None:
    languageService.setLanguage(languageService.french, persist=False)
    readyToGenerate(view, referenceWav, "Bonjour. M. Roy est là.")

    view.generateButton.click()
    qtbot.waitUntil(lambda: view.worker is None and view.result is not None, timeout=5000)

    assert fakeEngine.spoken == [("Bonjour.", "fr", 1.0), ("M. Roy est là.", "fr", 1.0)]


def testEnglishIsSentAsEn(view, qtbot, referenceWav, fakeEngine) -> None:
    readyToGenerate(view, referenceWav, "Hello.")

    view.generateButton.click()
    qtbot.waitUntil(lambda: view.worker is None and view.result is not None, timeout=5000)

    assert fakeEngine.spoken == [("Hello.", "en", 1.0)]


def testSwitchingLanguageRetranslatesTheTab(view, referenceWav) -> None:
    view.setReference(referenceWav, "Anna")

    languageService.setLanguage(languageService.french, persist=False)

    assert view.generateButton.text() == "Générer la parole"
    assert view.consentCheck.text() == "J'ai l'autorisation de cloner cette voix"
    assert view.voiceLabel.text() == "Voix : Anna"
    assert "usage non commercial" in view.licenseLabel.text()
    assert view.scriptEdit.placeholderText().startswith("Tapez ou collez")
    assert "français" in view.languageLabel.text()
    assert view.progressBar.format() == "%v / %m phrases"

    languageService.setLanguage(languageService.english, persist=False)
    assert view.generateButton.text() == "Generate Speech"


def testWithoutAVoiceItGivesGuidance(view, qtbot) -> None:
    view.consentCheck.setChecked(True)
    view.scriptEdit.setPlainText("Hello.")

    with qtbot.waitSignal(view.statusMessage) as blocker:
        view.generateButton.click()

    assert "Choose a voice" in blocker.args[0]
    assert view.worker is None


def testGeneratesThenPlays(view, qtbot, referenceWav, fakeEngine, fakePlayback) -> None:
    readyToGenerate(view, referenceWav)

    view.generateButton.click()
    qtbot.waitUntil(lambda: view.worker is None and view.result is not None, timeout=5000)

    assert [text for text, _, _ in fakeEngine.spoken] == ["Hello.", "World."]
    assert view.progressBar.value() == view.progressBar.maximum() == 2
    assert view.playResultButton.isEnabled()
    view.playResultButton.click()
    assert fakePlayback.played == [view.result]


def testCancelStopsTheRun(view, qtbot, referenceWav, fakeEngine) -> None:
    fakeEngine.gate = threading.Event()
    readyToGenerate(view, referenceWav, "One. Two. Three.")

    view.generateButton.click()
    assert view.cancelButton.isEnabled()
    assert not view.scriptEdit.isEnabled()
    assert fakeEngine.speakStarted.wait(5)
    view.cancelButton.click()
    fakeEngine.gate.set()
    qtbot.waitUntil(lambda: view.worker is None, timeout=5000)

    assert view.result is None
    assert len(fakeEngine.spoken) == 1
    assert view.scriptEdit.isEnabled()


def testAFailureGoesToTheErrorSignal(view, qtbot, referenceWav, fakeEngine) -> None:
    fakeEngine.failWith = RuntimeError("CUDA out of memory.")
    readyToGenerate(view, referenceWav)

    with qtbot.waitSignal(view.errorMessage, timeout=5000) as blocker:
        view.generateButton.click()
    qtbot.waitUntil(lambda: view.worker is None, timeout=5000)

    assert blocker.args[0] == "Generation Failed"
    assert "ran out of memory" in blocker.args[1]


def testExportWritesAWav(view, qtbot, tmp_path, toneClip, monkeypatch) -> None:
    view.result = toneClip(0.5)
    target = tmp_path / "out.wav"
    monkeypatch.setattr(view, "askExportPath", lambda: target)

    with qtbot.waitSignal(view.statusMessage, timeout=5000) as blocker:
        view.onExportClicked()
    qtbot.waitUntil(lambda: not view.tasks.isBusy, timeout=5000)

    assert target.is_file()
    assert "Exported" in blocker.args[0]


def testExportBeforeGeneratingGivesGuidance(view, qtbot) -> None:
    with qtbot.waitSignal(view.statusMessage) as blocker:
        view.onExportClicked()

    assert "Generate speech first" in blocker.args[0]



def chooseModel(view: GenerateView, engineId: str) -> None:
    combo = view.modelPicker.modelCombo
    index = combo.findData(engineId)
    combo.setCurrentIndex(index)
    combo.activated.emit(index)


def testSpeedIsOffForModelsWithoutIt(view) -> None:
    chooseModel(view, "chatterbox")
    assert not view.speedSpin.isEnabled()
    assert "no speed setting" in view.speedSpin.toolTip()
    assert "MIT" in view.licenseLabel.text()

    chooseModel(view, "xtts")
    assert view.speedSpin.isEnabled()
    assert "non-commercial" in view.licenseLabel.text().lower()


def testAModelNotInstalledYetGivesGuidance(view, qtbot, referenceWav) -> None:
    chooseModel(view, "zonos")
    readyToGenerate(view, referenceWav)

    with qtbot.waitSignal(view.statusMessage) as blocker:
        view.generateButton.click()

    assert "Zonos is not installed yet" in blocker.args[0]
    assert view.worker is None


def testTheChosenModelSpeaks(qtbot, fakePlayback, referenceWav) -> None:
    from conftest import FakeEngine

    from voiceCloningStudio.services.voiceCloning.engines import engineCatalog

    python = engineCatalog.venvPython("zonos")
    python.parent.mkdir(parents=True)
    python.write_text("")
    engineCatalog.installedMarker("zonos").write_text("today")
    made: dict[str, FakeEngine] = {}
    service = SynthesisService(
        isModelDownloaded=lambda: True, pauseSeconds=0.0,
        engineFactory=lambda engineId: made.setdefault(engineId, FakeEngine()),
    )
    view = GenerateView(service, fakePlayback)
    qtbot.addWidget(view)
    chooseModel(view, "zonos")
    readyToGenerate(view, referenceWav, "Hello.")

    view.generateButton.click()
    qtbot.waitUntil(lambda: view.worker is None and view.result is not None, timeout=5000)

    assert list(made) == ["zonos"]
    assert made["zonos"].spoken == [("Hello.", "en", 1.0)]
