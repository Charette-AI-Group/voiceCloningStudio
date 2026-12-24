"""Recording a reference clip from the microphone.

sounddevice delivers audio on its own thread through a callback, so recording
never touches the interface thread; the window only polls the length.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from typing import Any

import numpy as np

from voiceCloningStudio import appConfig
from voiceCloningStudio.models.voiceModels import AudioClip, MicrophoneInfo
from voiceCloningStudio.services.languageService import tr
from voiceCloningStudio.services.voiceCloning.inputLevelService import PeakTracker, applyGain
from voiceCloningStudio.services.voiceCloning.microphoneService import wasapiName

logger = logging.getLogger(__name__)

StreamFactory = Callable[[int, Callable[..., None], MicrophoneInfo | None], Any]


class RecordingError(Exception):
    """The microphone could not be opened or used."""


def openInputStream(
    sampleRate: int, callback: Callable[..., None], microphone: MicrophoneInfo | None = None
) -> Any:
    """A mono stream from the microphone, or from the system default when None."""
    import sounddevice

    device = None if microphone is None else microphone.index
    extraSettings = None
    if microphone is not None and microphone.hostApi == wasapiName:
        # Shared-mode WASAPI only opens at the device's own rate unless told to convert.
        extraSettings = sounddevice.WasapiSettings(auto_convert=True)
    return sounddevice.InputStream(
        samplerate=sampleRate,
        channels=1,
        dtype="float32",
        device=device,
        extra_settings=extraSettings,
        callback=callback,
    )


class RecorderService:
    def __init__(
        self,
        sampleRate: int = appConfig.recordSampleRate,
        streamFactory: StreamFactory = openInputStream,
    ) -> None:
        self.sampleRate = sampleRate
        self.streamFactory = streamFactory
        self.stream: Any = None
        self.blocks: list[np.ndarray] = []
        self.frameCount = 0
        self.lock = threading.Lock()
        # Set by the Microphone Level slider; applied to everything recorded.
        self.gain = 1.0
        self.level = PeakTracker()

    @property
    def isRecording(self) -> bool:
        return self.stream is not None

    @property
    def elapsedSeconds(self) -> float:
        with self.lock:
            return self.frameCount / self.sampleRate

    def start(self, microphone: MicrophoneInfo | None = None) -> None:
        if self.stream is not None:
            return
        with self.lock:
            self.blocks = []
            self.frameCount = 0
        self.level.take()
        try:
            stream = self.streamFactory(self.sampleRate, self.onAudio, microphone)
            stream.start()
        except Exception as error:  # PortAudio raises its own types and OSError.
            raise RecordingError(tr("microphoneFailed", detail=error)) from error
        self.stream = stream

    def onAudio(self, indata: np.ndarray, frames: int, timeInfo: object, status: object) -> None:
        if status:
            logger.debug("Recording status: %s", status)
        block = applyGain(indata[:, 0], self.gain)
        self.level.add(block)
        with self.lock:
            self.blocks.append(block)
            self.frameCount += frames

    def stop(self) -> AudioClip:
        stream, self.stream = self.stream, None
        if stream is not None:
            try:
                stream.stop()
                stream.close()
            except Exception:
                logger.exception("Closing the microphone stream failed")
        with self.lock:
            blocks, self.blocks = self.blocks, []
        samples = np.concatenate(blocks) if blocks else np.zeros(0, dtype=np.float32)
        return AudioClip(samples, self.sampleRate)

