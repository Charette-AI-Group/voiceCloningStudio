"""Tests for choosing the GPU or CPU, with a stand-in torch module."""

from __future__ import annotations

import sys
from types import SimpleNamespace

from voiceCloningStudio.services.voiceCloning import deviceService

# conftest replaces detectDevice for windows under test; these test the real one.
realDetectDevice = deviceService.detectDevice


def fakeTorch(available: bool, capability=(7, 5), archs=("sm_75", "sm_86")) -> SimpleNamespace:
    cuda = SimpleNamespace(
        is_available=lambda: available,
        get_device_name=lambda index: "NVIDIA TITAN RTX",
        get_device_capability=lambda index: capability,
        get_arch_list=lambda: list(archs),
    )
    return SimpleNamespace(cuda=cuda)


def testUsesTheGraphicsCardWhenAvailable(monkeypatch) -> None:
    monkeypatch.setitem(sys.modules, "torch", fakeTorch(True))

    device = realDetectDevice()

    assert device.isGpu
    assert "TITAN RTX" in device.label


def testFallsBackToTheCpu(monkeypatch) -> None:
    monkeypatch.setitem(sys.modules, "torch", fakeTorch(False))

    assert realDetectDevice().kind == "cpu"


def testACardThisTorchCannotDriveFallsBackToTheCpu(monkeypatch) -> None:
    monkeypatch.setitem(sys.modules, "torch", fakeTorch(True, capability=(5, 0)))

    device = realDetectDevice()

    assert device.kind == "cpu"
    assert "Not Supported" in device.label
