"""Tests for the Model list and installing a model, with setup stood in for."""

from __future__ import annotations

import pytest

from voiceCloningStudio.services import languageService
from voiceCloningStudio.services.voiceCloning.engines import engineCatalog, engineSetup
from voiceCloningStudio.services.voiceCloning.engines.engineSetup import SetupError
from voiceCloningStudio.ui.voiceCloning.modelPickerView import ModelPickerView


def markInstalled(engineId: str) -> None:
    python = engineCatalog.venvPython(engineId)
    python.parent.mkdir(parents=True, exist_ok=True)
    python.write_text("")
    engineCatalog.installedMarker(engineId).write_text("today")


@pytest.fixture
def picker(qtbot) -> ModelPickerView:
    view = ModelPickerView()
    qtbot.addWidget(view)
    return view


def items(view: ModelPickerView) -> list[str]:
    combo = view.modelCombo
    return [combo.itemText(i) for i in range(combo.count())]


def choose(view: ModelPickerView, engineId: str) -> None:
    index = view.modelCombo.findData(engineId)
    view.modelCombo.setCurrentIndex(index)
    view.modelCombo.activated.emit(index)


def testListsEveryModelAndMarksTheOnesToInstall(picker) -> None:
    assert items(picker)[0] == "XTTS v2"
    assert "Zonos (Not Installed)" in items(picker)
    assert "Chatterbox Multilingual (Not Installed)" in items(picker)
    assert picker.currentEngineId() == "xtts"
    assert picker.installButton.isHidden()
    assert "non-commercial" in picker.licenseText().lower()


def testChoosingAModelToInstallOffersInstall(picker, qtbot) -> None:
    with qtbot.waitSignal(picker.statusMessage) as blocker:
        choose(picker, "zonos")

    assert "not installed yet" in blocker.args[0]
    assert not picker.installButton.isHidden()
    assert picker.installButton.text() == "Install..."
    assert "Apache 2.0" in picker.licenseText()
    assert engineCatalog.loadSelectedEngine() == "zonos"


def testInstallingRunsSetupAndThenTheModelIsReady(picker, qtbot, monkeypatch) -> None:
    monkeypatch.setattr(picker, "askInstall", lambda info: True)

    def fakeSetup(engineId, callbacks, runner=None):
        callbacks.onStep(1, 2, "setupStepEnvironment")
        callbacks.onLine("almost there")
        markInstalled(engineId)

    monkeypatch.setattr(engineSetup, "runSetup", fakeSetup)
    choose(picker, "zonos")

    with qtbot.waitSignal(picker.engineChanged, timeout=5000) as blocker:
        picker.installButton.click()
        assert picker.installButton.text() == "Cancel Install"

    assert blocker.args == ["zonos"]
    qtbot.waitUntil(lambda: picker.setupWorker is None, timeout=5000)
    assert "Zonos" in items(picker)
    assert picker.installButton.isHidden()
    assert picker.installProgress.isHidden()


def testAFailedInstallGoesToTheErrorSignal(picker, qtbot, monkeypatch) -> None:
    monkeypatch.setattr(picker, "askInstall", lambda info: True)

    def failingSetup(engineId, callbacks, runner=None):
        raise SetupError("A setup step failed after several tries.")

    monkeypatch.setattr(engineSetup, "runSetup", failingSetup)
    choose(picker, "f5tts")

    with qtbot.waitSignal(picker.errorMessage, timeout=5000) as blocker:
        picker.installButton.click()

    assert blocker.args[0] == "Install Failed"
    qtbot.waitUntil(lambda: picker.setupWorker is None, timeout=5000)
    assert "F5-TTS (Not Installed)" in items(picker)


def testDecliningTheQuestionInstallsNothing(picker, monkeypatch) -> None:
    monkeypatch.setattr(picker, "askInstall", lambda info: False)
    choose(picker, "zonos")

    picker.installButton.click()

    assert picker.setupWorker is None


def testTheChoiceComesBackAndFollowsTheLanguage(qtbot) -> None:
    engineCatalog.saveSelectedEngine("chatterbox")
    view = ModelPickerView()
    qtbot.addWidget(view)
    assert view.currentEngineId() == "chatterbox"

    languageService.setLanguage(languageService.french, persist=False)

    assert view.modelLabel.text() == "&Modèle :"
    assert "Chatterbox Multilingual (non installé)" in items(view)
    assert view.installButton.text() == "Installer..."
    assert "licence MIT" in view.licenseText()
