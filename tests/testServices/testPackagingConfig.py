"""Packaging and frozen-build path helpers: version sync, uv lookup, worker scripts, selftest."""

from __future__ import annotations

import tomllib
from pathlib import Path

from voiceCloningStudio import __version__, appConfig, main
from voiceCloningStudio.services.voiceCloning.engines import engineCatalog, engineSetup


def testVersionMatchesEverywhere() -> None:
    raw = (appConfig.projectRoot / "pyproject.toml").read_text(encoding="utf-8")
    pyproject = tomllib.loads(raw)
    assert appConfig.appVersion == __version__
    assert appConfig.appVersion == pyproject["project"]["version"]


def testSyncWorkerScriptsCopiesBundledFiles(tmp_path, monkeypatch) -> None:
    bundled = tmp_path / "bundledEngines"
    (bundled / "common").mkdir(parents=True)
    (bundled / "zonos").mkdir(parents=True)
    (bundled / "common" / "workerProtocol.py").write_text("# protocol v1", encoding="utf-8")
    (bundled / "zonos" / "worker.py").write_text("# zonos v1", encoding="utf-8")

    target = tmp_path / "userEngines"
    monkeypatch.setattr(appConfig, "bundledEnginesDir", bundled)
    monkeypatch.setattr(appConfig, "enginesDir", target)

    engineCatalog.syncWorkerScripts("zonos")

    assert (target / "common" / "workerProtocol.py").read_text(encoding="utf-8") == "# protocol v1"
    assert (target / "zonos" / "worker.py").read_text(encoding="utf-8") == "# zonos v1"

    # An app upgrade updates the copied script.
    (bundled / "zonos" / "worker.py").write_text("# zonos v2", encoding="utf-8")
    engineCatalog.syncWorkerScripts("zonos")
    assert (target / "zonos" / "worker.py").read_text(encoding="utf-8") == "# zonos v2"


def testFindUvUsesBundledCopyWhenPresent(tmp_path, monkeypatch) -> None:
    fakeBundle = tmp_path / "bundle"
    fakeBundle.mkdir()
    bundledUv = fakeBundle / "uv.exe"
    bundledUv.write_bytes(b"uv")

    monkeypatch.setattr(appConfig, "bundleDir", fakeBundle)
    monkeypatch.setattr(engineSetup.sys, "executable", str(tmp_path / "elsewhere" / "app.exe"))
    monkeypatch.setattr(engineSetup.shutil, "which", lambda _name: None)

    assert Path(engineSetup.findUv()) == bundledUv


def testSelfTestWritesReport(tmp_path) -> None:
    report = tmp_path / "selftest.txt"
    code = main.runSelfTest(str(report))
    assert code == 0
    text = report.read_text(encoding="utf-8")
    assert f"version={appConfig.appVersion}" in text
    assert "iconFound=True" in text
    assert "manualFound=True" in text
    assert "frenchManualFound=True" in text
    assert "workersFound=True" in text
