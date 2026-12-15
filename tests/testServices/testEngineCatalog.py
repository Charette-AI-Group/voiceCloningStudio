"""Tests for the voice model catalog: installed state and the remembered choice."""

from __future__ import annotations

import pytest

from voiceCloningStudio import appConfig
from voiceCloningStudio.services import stringTable
from voiceCloningStudio.services.voiceCloning.engines import engineCatalog


@pytest.fixture(autouse=True)
def enginesHere(tmp_path, monkeypatch):
    monkeypatch.setattr(appConfig, "enginesDir", tmp_path / "engines")


def markInstalled(engineId: str) -> None:
    python = engineCatalog.venvPython(engineId)
    python.parent.mkdir(parents=True)
    python.write_text("")
    engineCatalog.installedMarker(engineId).write_text("today")


def testEveryEngineIsDescribedInBothLanguages() -> None:
    ids = [info.engineId for info in engineCatalog.catalog]
    assert ids[0] == "xtts"
    assert len(ids) == len(set(ids))
    for info in engineCatalog.catalog:
        assert info.descriptionKey in stringTable.strings
        assert info.licenseKey in stringTable.strings
        assert set(info.languages) == {"en", "fr"}


def testXttsIsAlwaysInstalledOthersNeedSetup() -> None:
    assert engineCatalog.isInstalled("xtts")
    assert not engineCatalog.isInstalled("zonos")

    markInstalled("zonos")

    assert engineCatalog.isInstalled("zonos")


def testAHalfFinishedInstallDoesNotCount() -> None:
    python = engineCatalog.venvPython("zonos")
    python.parent.mkdir(parents=True)
    python.write_text("")

    assert not engineCatalog.isInstalled("zonos")


def testTheChoiceIsRemembered() -> None:
    assert engineCatalog.loadSelectedEngine() == "xtts"

    engineCatalog.saveSelectedEngine("f5tts")
    assert engineCatalog.loadSelectedEngine() == "f5tts"

    engineCatalog.saveSelectedEngine("gone")
    assert engineCatalog.loadSelectedEngine() == "xtts"


def testExternalEnginesSetUpPythonAndTorchFirst() -> None:
    for info in engineCatalog.catalog:
        steps = engineCatalog.setupSteps(info.engineId)
        if not info.external:
            assert steps == ()
            continue
        assert steps[0].kind == "venv"
        assert steps[-1].kind == "prefetch"
        assert engineCatalog.workerScript(info.engineId).name == "worker.py"
