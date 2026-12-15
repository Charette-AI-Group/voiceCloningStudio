"""Tests for the Generate tab, with a stand-in engine and speakers."""

from __future__ import annotations

import threading

import pytest

from voiceCloningStudio.models.voiceModels import DeviceInfo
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
    view.setDevice(DeviceInfo("cpu", "CPU"))
    view.scriptEdit.setPlainText(text)
    view.consentCheck.setChecked(True)


def testGenerateWaitsForConsent(view) -> None:
    assert not view.generateButton.isEnabled()
    view.consentCheck.setChecked(True)
    assert view.generateButton.isEnabled()


def testDefaultsToEnglishWithFrenchAvailable(view) -> None:
    assert view.languageCombo.currentData() == "en"
    assert view.languageCombo.findData("fr") >= 0
    assert view.speedSpin.value() == 1.0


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
