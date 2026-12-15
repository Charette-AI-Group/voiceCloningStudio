"""Listing the microphones on this PC, and remembering which one to record with.

PortAudio (under sounddevice) reads the device list once, when it starts, so a
USB microphone plugged in later only shows up after PortAudio is restarted.
listMicrophones(rescan=True) does that; it must not run while recording.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping, Sequence
from typing import Any

from voiceCloningStudio.models.voiceModels import MicrophoneInfo, MicrophoneList
from voiceCloningStudio.services import settingsService
from voiceCloningStudio.services.languageService import tr

logger = logging.getLogger(__name__)

microphoneKey = "recording/microphone"
wasapiName = "Windows WASAPI"
# Windows lists every microphone once per audio system. WASAPI gives full names
# (MME cuts them at 31 characters) and only active devices; the rest are
# fallbacks for PCs, or systems, without it.
preferredHostApis = (
    wasapiName, "MME", "Windows DirectSound", "Core Audio", "PulseAudio", "ALSA"
)
# Windows' stand-ins for "whatever is the default"; System Default covers them.
virtualInputs = frozenset({"Microsoft Sound Mapper - Input", "Primary Sound Capture Driver"})


class MicrophoneError(Exception):
    """The list of microphones could not be read."""


def loadBackend() -> Any:
    import sounddevice

    return sounddevice


def listMicrophones(rescan: bool = False) -> MicrophoneList:
    """The microphones available now; rescan=True also finds newly connected ones."""
    try:
        backend = loadBackend()
        if rescan:
            restartPortAudio(backend)
        hostApis = list(backend.query_hostapis())
        devices = list(backend.query_devices())
    except Exception as error:  # PortAudio raises its own types and OSError.
        logger.exception("Listing microphones failed")
        raise MicrophoneError(tr("microphoneListFailed", detail=error)) from error
    microphones = collectMicrophones(hostApis, devices)
    logger.info("Microphones: %s", [mic.name for mic in microphones.microphones])
    return microphones


def restartPortAudio(backend: Any) -> None:
    # play() keeps its stream for a later stop(); that stream belongs to the
    # PortAudio session about to end, so close it now and forget it.
    backend.stop()
    if hasattr(backend, "_last_callback"):
        backend._last_callback = None
    backend._terminate()
    backend._initialize()


def chooseHostApi(
    hostApis: Sequence[Mapping[str, Any]], devices: Sequence[Mapping[str, Any]]
) -> int | None:
    withInputs = {device["hostapi"] for device in devices if device["max_input_channels"] > 0}
    for name in preferredHostApis:
        for index, hostApi in enumerate(hostApis):
            if hostApi["name"] == name and index in withInputs:
                return index
    return min(withInputs) if withInputs else None


def collectMicrophones(
    hostApis: Sequence[Mapping[str, Any]], devices: Sequence[Mapping[str, Any]]
) -> MicrophoneList:
    hostIndex = chooseHostApi(hostApis, devices)
    if hostIndex is None:
        return MicrophoneList()
    hostName = str(hostApis[hostIndex]["name"])
    defaultIndex = hostApis[hostIndex].get("default_input_device", -1)
    seen: set[str] = set()
    microphones: list[MicrophoneInfo] = []
    for index, device in enumerate(devices):
        name = str(device["name"]).strip()
        if device["hostapi"] != hostIndex or device["max_input_channels"] <= 0:
            continue
        if name in virtualInputs or name in seen:
            continue
        seen.add(name)
        microphones.append(MicrophoneInfo(name, index, hostName, index == defaultIndex))
    return MicrophoneList(tuple(microphones))


def loadPreferredName() -> str:
    """The microphone chosen last time, by name; "" means the system default."""
    value = settingsService.openSettings().value(microphoneKey, "")
    return value if isinstance(value, str) else ""


def savePreferredName(name: str) -> None:
    settingsService.writeValue(microphoneKey, name)
