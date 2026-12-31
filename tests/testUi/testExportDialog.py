"""The Export button and File > Export Result... suggest where and how to save."""

from __future__ import annotations

import datetime
import re
import threading
from pathlib import Path

import pytest
from PySide6.QtWidgets import QFileDialog

from voiceCloningStudio import appConfig
from voiceCloningStudio.models.voiceModels import DeviceInfo, GeneratedInfo
from voiceCloningStudio.services import languageService
from voiceCloningStudio.services.languageService import tr
from voiceCloningStudio.services.voiceCloning import audioFileService
from voiceCloningStudio.services.voiceCloning.engines import engineCatalog
from voiceCloningStudio.services.voiceCloning.synthesisService import SynthesisService
from voiceCloningStudio.ui.mainWindow import MainWindow
from voiceCloningStudio.ui.voiceCloning.generateView import GenerateView


@pytest.fixture
def view(qtbot, fakeEngine, fakePlayback) -> GenerateView:
    service = SynthesisService(fakeEngine, isModelDownloaded=lambda: True, pauseSeconds=0.0)
    generateView = GenerateView(service, fakePlayback)
    qtbot.addWidget(generateView)
    combo = generateView.modelPicker.modelCombo
    combo.setCurrentIndex(combo.findData("xtts"))
    return generateView


@pytest.fixture
def dialogs(monkeypatch) -> list[tuple]:
    shown: list[tuple] = []

    def getSaveFileName(*args):
        shown.append(args)
        return "", ""

    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(getSaveFileName))
    return shown


def start(view: GenerateView, referenceWav: Path, label: str) -> None:
    view.setReference(referenceWav, label)
    view.setDevice(DeviceInfo("cpu"))
    view.scriptEdit.setPlainText("Hello.")
    view.consentCheck.setChecked(True)
    view.onGenerateClicked()


@pytest.mark.parametrize(
    ("language", "label"),
    [
        (languageService.english, "Francois2"),
        (languageService.english, "Microphone Recording"),
        (languageService.french, "Enregistrement au micro"),
        (languageService.french, "ma voix.wav"),
    ],
)
def testExportSuggestsTheFolderAndName(view, qtbot, referenceWav, dialogs, language, label) -> None:
    languageService.setLanguage(language, persist=False)
    before = datetime.datetime.now().replace(second=0, microsecond=0)
    start(view, referenceWav, label)
    qtbot.waitUntil(lambda: view.worker is None and view.result is not None, timeout=5000)
    after = datetime.datetime.now()

    view.exportButton.click()

    assert len(dialogs) == 1
    path = Path(dialogs[0][2])
    assert path.parent == appConfig.generatedVoicesDir
    allowed = {
        f"{label} - XTTS v2 - {moment.strftime('%Y-%m-%d %H-%M')}.wav"
        for moment in (before, after)
    }
    assert path.name in allowed


@pytest.mark.parametrize("ffmpeg", [None, "ffmpeg"])
def testFileTypesStayTheSame(view, qtbot, referenceWav, dialogs, monkeypatch, ffmpeg) -> None:
    start(view, referenceWav, "Anna")
    qtbot.waitUntil(lambda: view.worker is None and view.result is not None, timeout=5000)
    monkeypatch.setattr(audioFileService, "findFfmpeg", lambda: ffmpeg)

    view.exportButton.click()

    expected = tr("exportFilterWav")
    if ffmpeg:
        expected += ";;" + tr("exportFilterMp3")
    assert dialogs[0][3] == expected


def testNameKeepsTheVoiceAndModelThatMadeTheResult(
    view, qtbot, referenceWav, fakeEngine, dialogs
) -> None:
    fakeEngine.gate = threading.Event()
    start(view, referenceWav, "Anna")
    assert fakeEngine.speakStarted.wait(5)
    view.setReference(referenceWav, "Benoit")
    combo = view.modelPicker.modelCombo
    combo.setCurrentIndex(combo.findData("chatterbox"))
    fakeEngine.gate.set()
    qtbot.waitUntil(lambda: view.worker is None and view.result is not None, timeout=5000)

    first = view.result
    view.setReference(referenceWav, "Claire")
    assert view.resultInfo is not None
    view.resultInfo = type(view.resultInfo)(
        view.resultInfo.voiceName, view.resultInfo.modelName,
        datetime.datetime(2026, 12, 31, 7, 26),
    )
    view.exportButton.click()
    expected = appConfig.generatedVoicesDir / "Anna - XTTS v2 - 2026-12-31 07-26.wav"
    assert Path(dialogs[-1][2]) == expected

    # A later failed generation leaves the earlier result and its name.
    combo.setCurrentIndex(combo.findData("xtts"))
    fakeEngine.gate = None
    fakeEngine.failWith = RuntimeError("CUDA out of memory.")
    view.onGenerateClicked()
    qtbot.waitUntil(lambda: view.worker is None, timeout=5000)
    assert view.result is first
    view.exportButton.click()
    assert Path(dialogs[-1][2]) == expected

    expected.write_bytes(b"earlier export")
    view.exportButton.click()
    assert Path(dialogs[-1][2]).name == "Anna - XTTS v2 - 2026-12-31 07-26 (2).wav"


def testFileMenuOpensTheSameExportDialog(qtbot, referenceWav, toneClip, dialogs) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    view = window.generateView
    window.voiceTab.referenceView.setClip(toneClip(8.0), "Anna", referenceWav)
    view.pendingSource = ("Anna", engineCatalog.findEngine("chatterbox").displayName)
    view.onGenerated(toneClip(0.5))

    window.saveAction.trigger()

    assert len(dialogs) == 1
    path = Path(dialogs[0][2])
    assert path.parent == appConfig.generatedVoicesDir
    assert re.fullmatch(
        r"Anna - Chatterbox Multilingual - \d{4}-\d{2}-\d{2} \d{2}-\d{2}\.wav", path.name)
    assert isinstance(view.resultInfo, GeneratedInfo)


def testFolderProblemIsReported(view, qtbot, referenceWav, toneClip, dialogs) -> None:
    appConfig.generatedVoicesDir.parent.mkdir(parents=True, exist_ok=True)
    appConfig.generatedVoicesDir.write_text("not a folder")
    view.setReference(referenceWav, "Anna")
    view.pendingSource = ("Anna", "XTTS v2")
    view.onGenerated(toneClip(0.5))
    view.updateControls()

    with qtbot.waitSignal(view.errorMessage, timeout=5000):
        view.exportButton.click()
    assert dialogs == []
