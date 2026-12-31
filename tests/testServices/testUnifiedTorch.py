"""Tests for unified CPU/GPU PyTorch selection and upgrading installed extra engines."""

from __future__ import annotations

import sys
from types import SimpleNamespace

from voiceCloningStudio import appConfig
from voiceCloningStudio.services.voiceCloning import gpuSupportService
from voiceCloningStudio.services.voiceCloning.engines import (
    chatterboxSpec,
    commonSteps,
    engineCatalog,
    f5ttsSpec,
    openvoiceSpec,
    zonosSpec,
)
from voiceCloningStudio.services.voiceCloning.engines.engineSetup import SetupCallbacks


def fakeTorch(cudaAvailable: bool) -> SimpleNamespace:
    return SimpleNamespace(cuda=SimpleNamespace(is_available=lambda: cudaAvailable))


def markInstalled(engineId: str) -> None:
    engineCatalog.installedMarker(engineId).parent.mkdir(parents=True, exist_ok=True)
    engineCatalog.installedMarker(engineId).write_text("ok", encoding="utf-8")
    py = engineCatalog.venvPython(engineId)
    py.parent.mkdir(parents=True, exist_ok=True)
    py.write_text("", encoding="utf-8")


def testCpuOnlyPcUsesSmallCpuPyTorchForAllExtraEngines(monkeypatch) -> None:
    monkeypatch.setitem(sys.modules, "torch", fakeTorch(False))

    assert not commonSteps.shouldUseGpuTorch()
    for spec in (chatterboxSpec, f5ttsSpec, openvoiceSpec, zonosSpec):
        steps = spec.steps()
        downloads = [step for step in steps if step.kind == "download"]
        assert any("torch-2.6.0+cpu" in step.arguments[1] for step in downloads)
        assert any(step.labelKey == "setupStepDownloadTorchCpu" for step in downloads)
        assert not any("cu124" in step.arguments[1] for step in downloads)
    # Estimated size reflects the ~2.3 GB smaller CPU PyTorch download.
    assert engineCatalog.estimatedInstallSizeGb("openvoice") < openvoiceSpec.info.installSizeGb


def testSourceInstallWithCudaUsesGpuPyTorchAutomatically(monkeypatch) -> None:
    monkeypatch.setitem(sys.modules, "torch", fakeTorch(True))

    assert commonSteps.shouldUseGpuTorch()
    steps = chatterboxSpec.steps()
    downloads = [step for step in steps if step.kind == "download"]
    assert any("torch-2.6.0+cu124" in step.arguments[1] for step in downloads)
    assert engineCatalog.estimatedInstallSizeGb("chatterbox") == chatterboxSpec.info.installSizeGb


def testExtraEngineInstalledAfterGpuSupportGetsGpuPyTorch(monkeypatch) -> None:
    monkeypatch.setitem(sys.modules, "torch", fakeTorch(False))
    markInstalled(gpuSupportService.gpuSupportEngineId)

    assert commonSteps.shouldUseGpuTorch()
    steps = f5ttsSpec.steps()
    downloads = [step for step in steps if step.kind == "download"]
    assert any("torch-2.6.0+cu124" in step.arguments[1] for step in downloads)


def testGpuSupportInstallUpgradesAlreadyInstalledExtraEngines(monkeypatch) -> None:
    monkeypatch.setitem(sys.modules, "torch", fakeTorch(False))
    markInstalled("openvoice")
    markInstalled("chatterbox")

    ranSteps: list[tuple[str, str, tuple[str, ...]]] = []

    class FakeRunner:
        def __init__(self, engineId: str, _callbacks: SetupCallbacks) -> None:
            self.engineId = engineId

        def runStep(self, step) -> None:
            ranSteps.append((self.engineId, step.kind, step.arguments))

        def pipInstall(self, requirements) -> None:
            ranSteps.append((self.engineId, "pipUpgrade", tuple(requirements)))

    reportedSteps: list[tuple[int, int, str]] = []
    callbacks = SetupCallbacks(
        onStep=lambda idx, total, key: reportedSteps.append((idx, total, key)),
        onLine=lambda _line: None,
        isCancelled=lambda: False,
    )

    gpuSupportService.installGpuSupport(
        callbacks,
        runner=FakeRunner(gpuSupportService.gpuSupportEngineId, callbacks),
        upgradeRunnerFactory=FakeRunner,
    )

    assert gpuSupportService.installedMarker().is_file()
    # 4 base xttsGpu steps + 2 installed extra engines upgraded.
    assert len(reportedSteps) == 6
    assert [s[2] for s in reportedSteps[-2:]] == [
        "setupStepUpgradeEngine",
        "setupStepUpgradeEngine",
    ]
    upgrades = [entry for entry in ranSteps if entry[1] == "pipUpgrade"]
    assert [entry[0] for entry in upgrades] == ["chatterbox", "openvoice"]
    for _, _, reqs in upgrades:
        assert any("torch-2.6.0+cu124" in r for r in reqs)
        assert any("torchaudio-2.6.0+cu124" in r for r in reqs)
    assert appConfig.enginesDir.exists()
