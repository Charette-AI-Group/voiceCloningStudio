"""Listening to the microphone to show its level, without keeping any sound."""

from __future__ import annotations

import logging
from typing import Any

import numpy as np

from voiceCloningStudio import appConfig
from voiceCloningStudio.models.voiceModels import MicrophoneInfo
from voiceCloningStudio.services.languageService import tr
from voiceCloningStudio.services.voiceCloning.inputLevelService import PeakTracker, applyGain
from voiceCloningStudio.services.voiceCloning.recorderService import (
    RecordingError,
    StreamFactory,
    openInputStream,
)

logger = logging.getLogger(__name__)


class LevelMonitorService:
    def __init__(
        self,
        sampleRate: int = appConfig.recordSampleRate,
        streamFactory: StreamFactory = openInputStream,
    ) -> None:
        self.sampleRate = sampleRate
        self.streamFactory = streamFactory
        self.stream: Any = None
        self.gain = 1.0
        self.level = PeakTracker()

    @property
    def isRunning(self) -> bool:
        return self.stream is not None

    def start(self, microphone: MicrophoneInfo | None = None) -> None:
        if self.stream is not None:
            return
        self.level.take()
        try:
            stream = self.streamFactory(self.sampleRate, self.onAudio, microphone)
            stream.start()
        except Exception as error:  # PortAudio raises its own types and OSError.
            raise RecordingError(tr("microphoneFailed", detail=error)) from error
        self.stream = stream

    def onAudio(self, indata: np.ndarray, frames: int, timeInfo: object, status: object) -> None:
        self.level.add(applyGain(indata[:, 0], self.gain))

    def stop(self) -> None:
        stream, self.stream = self.stream, None
        if stream is None:
            return
        try:
            stream.stop()
            stream.close()
        except Exception:
            logger.exception("Closing the microphone test stream failed")
