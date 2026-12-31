"""Tests for NVIDIA GPU detection, driver checks, and the XTTS GPU worker service."""

from __future__ import annotations

import json
import subprocess
import sys
from types import SimpleNamespace

from voiceCloningStudio import appConfig
from voiceCloningStudio.models.voiceModels import DeviceInfo, DeviceInventory, HardwareGpu
from voiceCloningStudio.services.voiceCloning import deviceService, gpuSupportService
from voiceCloningStudio.services.voiceCloning.engines.workerClient import WorkerEngine

realDetectDevices = deviceService.detectDevices


def fakeTorch(
    available: bool,
    gpus: tuple[tuple[str, tuple[int, int]], ...] = (("NVIDIA TITAN RTX", (7, 5)),),
    archs: tuple[str, ...] = ("sm_75", "sm_86"),
) -> SimpleNamespace:
    cuda = SimpleNamespace(
        is_available=lambda: available,
        device_count=lambda: len(gpus) if available else 0,
        get_device_name=lambda index: gpus[index][0],
        get_device_capability=lambda index: gpus[index][1],
        get_arch_list=lambda: list(archs),
    )
    return SimpleNamespace(cuda=cuda)


def completed(stdout: str = "", returncode: int = 0) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(["cmd"], returncode, stdout=stdout, stderr="")


def testDriverCompatibilityCheck() -> None:
    assert gpuSupportService.isDriverCompatible("551.61")
    assert gpuSupportService.isDriverCompatible("610.88")
    assert not gpuSupportService.isDriverCompatible("551.60")
    assert not gpuSupportService.isDriverCompatible("536.23")
    assert not gpuSupportService.isDriverCompatible("unknown")


def testDetectHardwareNvidiaGpusFiltersOldDrivers() -> None:
    csv = "0, NVIDIA TITAN RTX, 610.88\n1, GeForce GTX 1060, 536.23\n"
    gpus = gpuSupportService.detectHardwareNvidiaGpus(
        commandRunner=lambda cmd, timeout: completed(csv),
        smiFinder=lambda: "nvidia-smi",
    )
    assert gpus == (HardwareGpu(index=0, name="NVIDIA TITAN RTX", driverVersion="610.88"),)


def testDetectHardwareNvidiaGpusReturnsEmptyWhenSmiMissing() -> None:
    gpus = gpuSupportService.detectHardwareNvidiaGpus(smiFinder=lambda: None)
    assert gpus == ()


def testDetectDevicesListsCpuFirstFollowedByAllUsableCudaGpus(monkeypatch) -> None:
    monkeypatch.setitem(
        sys.modules,
        "torch",
        fakeTorch(True, gpus=(("NVIDIA TITAN RTX", (7, 5)), ("NVIDIA RTX 4090", (8, 9))),
                  archs=("sm_75", "sm_89")),
    )

    inventory = realDetectDevices()

    assert not inventory.gpuSupportNeeded
    assert [d.deviceId for d in inventory.devices] == ["cpu", "cuda:0", "cuda:1"]
    assert inventory.devices[1].label == "NVIDIA TITAN RTX"
    assert inventory.devices[2].label == "NVIDIA RTX 4090"


def testFreshCpuOnlyInstallWithCompatibleNvidiaGpuOffersDownload(monkeypatch) -> None:
    monkeypatch.setitem(sys.modules, "torch", fakeTorch(False))
    monkeypatch.setattr(gpuSupportService, "isInstalled", lambda: False)
    monkeypatch.setattr(
        gpuSupportService,
        "detectHardwareNvidiaGpus",
        lambda: (HardwareGpu(0, "NVIDIA GeForce RTX 4070", "566.14"),),
    )

    inventory = realDetectDevices()

    assert [d.deviceId for d in inventory.devices] == ["cpu"]
    assert inventory.gpuSupportNeeded
    assert inventory.detectedGpuNames == ("NVIDIA GeForce RTX 4070",)
    assert inventory.gpuSupportSizeGb == gpuSupportService.gpuSupportSizeGb


def testFreshCpuOnlyInstallWithoutNvidiaGpuListsOnlyCpu(monkeypatch) -> None:
    monkeypatch.setitem(sys.modules, "torch", fakeTorch(False))
    monkeypatch.setattr(gpuSupportService, "isInstalled", lambda: False)
    monkeypatch.setattr(gpuSupportService, "detectHardwareNvidiaGpus", lambda: ())

    inventory = realDetectDevices()

    assert [d.deviceId for d in inventory.devices] == ["cpu"]
    assert not inventory.gpuSupportNeeded


def testCpuOnlyInstallWithGpuSupportInstalledListsWorkerGpus(monkeypatch) -> None:
    monkeypatch.setitem(sys.modules, "torch", fakeTorch(False))
    monkeypatch.setattr(gpuSupportService, "isInstalled", lambda: True)
    payload = json.dumps({
        "archs": ["sm_75", "sm_86"],
        "gpus": [{"index": 0, "name": "NVIDIA TITAN RTX", "capability": [7, 5]}],
    })
    monkeypatch.setattr(
        gpuSupportService,
        "runSubprocess",
        lambda cmd, timeout: completed(payload),
    )

    inventory = realDetectDevices()

    assert not inventory.gpuSupportNeeded
    assert [d.deviceId for d in inventory.devices] == ["cpu", "cuda:0"]
    assert inventory.devices[1].useGpuWorker is True


def testChooseInitialDeviceFallsBackToCpuWhenSavedGpuDisappears() -> None:
    inventory = DeviceInventory(devices=(DeviceInfo("cpu"),))

    chosen, fellBack = deviceService.chooseInitialDevice(inventory, "cuda:0")

    assert chosen.deviceId == "cpu"
    assert fellBack is True


def testSynthesisServiceReloadsOnDeviceChangeAndGpuWorker(referenceWav, fakeEngine) -> None:
    from voiceCloningStudio.models.voiceModels import SynthesisRequest
    from voiceCloningStudio.services.voiceCloning.synthesisService import (
        SynthesisCallbacks,
        SynthesisService,
    )

    created: list[str] = []
    workerFake = type(fakeEngine)()

    def factory(engineId: str):
        created.append(engineId)
        return workerFake if engineId == "xttsGpu" else fakeEngine

    service = SynthesisService(engineFactory=factory, isModelDownloaded=lambda: True)
    callbacks = SynthesisCallbacks(
        onStatus=lambda _m: None, onProgress=lambda _a, _b: None, isCancelled=lambda: False
    )
    request = SynthesisRequest(text="Hello.", language="en", referencePath=referenceWav)

    service.synthesize(request, DeviceInfo("cpu"), callbacks)
    assert fakeEngine.loadCount == 1

    # Switching from CPU to GPU worker uses the xttsGpu worker engine.
    service.synthesize(
        request, DeviceInfo("cuda", "TITAN RTX", index=0, useGpuWorker=True), callbacks
    )
    assert "xttsGpu" in created
    assert workerFake.loadCount == 1

    # Switching back to CPU reloads the in-process engine.
    service.synthesize(request, DeviceInfo("cpu"), callbacks)
    assert fakeEngine.loadCount == 2


def testGpuWorkerEngineAllowsOnlineModelDownloads() -> None:
    assert WorkerEngine(gpuSupportService.gpuSupportEngineId).displayName() == "XTTS v2"
    assert gpuSupportService.gpuSupportDir() == appConfig.enginesDir / "xttsGpu"
