"""Which processor the voice model runs on: the graphics card when it can, else the CPU."""

from __future__ import annotations

import logging

from voiceCloningStudio.models.voiceModels import DeviceInfo
from voiceCloningStudio.services.languageService import tr

logger = logging.getLogger(__name__)


def detectDevice() -> DeviceInfo:
    """Slow on first call (imports torch); run it off the interface thread."""
    try:
        import torch
    except ImportError as error:
        logger.warning("PyTorch is not available: %s", error)
        return DeviceInfo("cpu", reason="noTorch")
    if not torch.cuda.is_available():
        return DeviceInfo("cpu")
    name = torch.cuda.get_device_name(0)
    major, minor = torch.cuda.get_device_capability(0)
    # A card older than this torch build supports reports available and then
    # fails on the first kernel; better to say so and use the CPU.
    if f"sm_{major}{minor}" not in torch.cuda.get_arch_list():
        logger.warning("%s (sm_%s%s) is not supported by this torch build", name, major, minor)
        return DeviceInfo("cpu", name, reason="unsupported")
    return DeviceInfo("cuda", name)


def describeDevice(device: DeviceInfo) -> str:
    """How the device reads in the current language, e.g. "GPU - NVIDIA TITAN RTX"."""
    if device.isGpu:
        return tr("deviceGpu", name=device.label)
    if device.reason == "noTorch":
        return tr("deviceCpuNoTorch")
    if device.reason == "unsupported":
        return tr("deviceCpuUnsupported", name=device.label)
    return tr("deviceCpuNamed", name=device.label) if device.label else tr("deviceCpu")
