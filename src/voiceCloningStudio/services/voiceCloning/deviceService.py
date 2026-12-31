"""Which processor the voice model runs on: CPU and any usable NVIDIA graphics cards."""

from __future__ import annotations

import logging

from voiceCloningStudio.models.voiceModels import DeviceInfo, DeviceInventory
from voiceCloningStudio.services import settingsService
from voiceCloningStudio.services.languageService import tr
from voiceCloningStudio.services.voiceCloning import gpuSupportService

logger = logging.getLogger(__name__)

deviceKey = "voiceCloning/device"


def detectInProcessGpus() -> tuple[DeviceInfo, tuple[DeviceInfo, ...]]:
    """Inspect this Python environment's torch module: returns (cpuInfo, usableGpus)."""
    try:
        import torch
    except ImportError as error:
        logger.warning("PyTorch is not available: %s", error)
        return DeviceInfo("cpu", reason="noTorch"), ()
    if not torch.cuda.is_available():
        return DeviceInfo("cpu"), ()
    archs = set(torch.cuda.get_arch_list())
    count = torch.cuda.device_count()
    gpus: list[DeviceInfo] = []
    unsupportedName = ""
    for index in range(count):
        name = torch.cuda.get_device_name(index)
        major, minor = torch.cuda.get_device_capability(index)
        # A card older than this torch build supports reports available and then
        # fails on the first kernel; better to skip it and use the CPU.
        if archs and f"sm_{major}{minor}" not in archs:
            logger.warning("%s (sm_%s%s) is not supported by this torch build", name, major, minor)
            unsupportedName = unsupportedName or name
            continue
        gpus.append(DeviceInfo("cuda", name, index=index))
    if not gpus and unsupportedName:
        return DeviceInfo("cpu", unsupportedName, reason="unsupported"), ()
    return DeviceInfo("cpu"), tuple(gpus)


def detectDevice() -> DeviceInfo:
    """Slow on first call (imports torch); run it off the interface thread."""
    cpuInfo, gpus = detectInProcessGpus()
    return gpus[0] if gpus else cpuInfo


def detectDevices() -> DeviceInventory:
    """All devices the picker should offer, with CPU always first."""
    cpuInfo, gpus = detectInProcessGpus()
    if gpus:
        return DeviceInventory(devices=(cpuInfo, *gpus))
    if cpuInfo.reason in ("noTorch", "unsupported"):
        return DeviceInventory(devices=(cpuInfo,))
    if gpuSupportService.isInstalled():
        workerGpus = gpuSupportService.detectWorkerGpus()
        if workerGpus:
            return DeviceInventory(devices=(cpuInfo, *workerGpus))
    hardwareGpus = gpuSupportService.detectHardwareNvidiaGpus()
    if hardwareGpus:
        return DeviceInventory(
            devices=(cpuInfo,),
            gpuSupportNeeded=True,
            detectedGpuNames=tuple(gpu.name for gpu in hardwareGpus),
            gpuSupportSizeGb=gpuSupportService.gpuSupportSizeGb,
        )
    return DeviceInventory(devices=(cpuInfo,))


def loadSelectedDeviceId() -> str:
    value = settingsService.openSettings().value(deviceKey, "")
    return value if isinstance(value, str) else ""


def saveSelectedDeviceId(deviceId: str) -> None:
    settingsService.writeValue(deviceKey, deviceId)


def chooseInitialDevice(inventory: DeviceInventory, savedId: str) -> tuple[DeviceInfo, bool]:
    """Pick the starting device from inventory.

    Returns (chosenDevice, savedGpuWasMissing). When nothing has been saved yet,
    prefers the first usable GPU if one is available; otherwise uses CPU.
    """
    cpu = inventory.devices[0]
    if savedId:
        for device in inventory.devices:
            if device.deviceId == savedId:
                return device, False
        return cpu, savedId.startswith("cuda")
    firstGpu = next((device for device in inventory.devices if device.isGpu), None)
    return (firstGpu or cpu), False


def formatDeviceOption(device: DeviceInfo) -> str:
    """Label inside the Voice tab's Device combo box."""
    if device.isGpu:
        return tr("deviceOptionGpu", index=device.index, name=device.label)
    return tr("deviceOptionCpu")


def describeDevice(device: DeviceInfo) -> str:
    """How the device reads in the current language, e.g. 'GPU 0 - NVIDIA TITAN RTX'."""
    if device.isGpu:
        return tr("deviceGpu", index=device.index, name=device.label)
    if device.reason == "noTorch":
        return tr("deviceCpuNoTorch")
    if device.reason == "unsupported":
        return tr("deviceCpuUnsupported", name=device.label)
    return tr("deviceCpuNamed", name=device.label) if device.label else tr("deviceCpu")
