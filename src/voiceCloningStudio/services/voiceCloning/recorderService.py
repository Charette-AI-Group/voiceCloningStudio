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
from voiceCloningStudio.models.voiceModels import AudioClip

logger = logging.getLogger(__name__)

StreamFactory = Callable[[int, Callable[..., None]], Any]


class RecordingError(Exception):
    """The microphone could not be opened or used."""


def openInputStream(sampleRate: int, callback: Callable[..., None]) -> Any:
    import sounddevice

    return sounddevice.InputStream(
        samplerate=sampleRate, channels=1, dtype="float32", callback=callback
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

    @property
    def isRecording(self) -> bool:
        return self.stream is not None

    @property
    def elapsedSeconds(self) -> float:
        with self.lock:
            return self.frameCount / self.sampleRate

    def start(self) -> None:
        if self.stream is not None:
            return
        with self.lock:
            self.blocks = []
            self.frameCount = 0
        try:
            stream = self.streamFactory(self.sampleRate, self.onAudio)
            stream.start()
        except Exception as error:  # PortAudio raises its own types and OSError.
            raise RecordingError(
                f"Could not open the microphone.\n\n{error}\n\n"
                "Check that a microphone is connected and that Windows lets apps use it "
                "(Settings > Privacy & Security > Microphone)."
            ) from error
        self.stream = stream

    def onAudio(self, indata: np.ndarray, frames: int, timeInfo: object, status: object) -> None:
        if status:
            logger.debug("Recording status: %s", status)
        with self.lock:
            self.blocks.append(np.array(indata[:, 0], dtype=np.float32))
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
