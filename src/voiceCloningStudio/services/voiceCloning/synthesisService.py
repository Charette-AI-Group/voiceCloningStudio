"""Turning a script into one clip: split it, speak each piece, join the pieces."""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import numpy as np

from voiceCloningStudio import appConfig
from voiceCloningStudio.models.voiceModels import AudioClip, DeviceInfo, SynthesisRequest
from voiceCloningStudio.services.languageService import tr
from voiceCloningStudio.services.voiceCloning import audioFileService, xttsEngine
from voiceCloningStudio.services.voiceCloning.deviceService import describeDevice
from voiceCloningStudio.services.voiceCloning.textSplitter import splitIntoChunks

logger = logging.getLogger(__name__)


class SynthesisCancelled(Exception):
    """The user pressed Cancel. Not a failure."""


class SpeechEngine(Protocol):
    @property
    def isLoaded(self) -> bool: ...

    @property
    def sampleRate(self) -> int: ...

    def load(self, device: DeviceInfo) -> None: ...

    def prepareVoice(self, referencePath: Path) -> None: ...

    def speak(self, text: str, language: str, speed: float) -> np.ndarray: ...


@dataclass
class SynthesisCallbacks:
    onStatus: Callable[[str], None]
    onProgress: Callable[[int, int], None]
    isCancelled: Callable[[], bool]


class SynthesisService:
    """Owns the engine, so the model loads once and stays loaded between runs."""

    def __init__(
        self,
        engine: SpeechEngine | None = None,
        isModelDownloaded: Callable[[], bool] = xttsEngine.isModelDownloaded,
        pauseSeconds: float = appConfig.sentencePauseSeconds,
    ) -> None:
        self.engine: SpeechEngine = engine or xttsEngine.XttsEngine()
        self.isModelDownloaded = isModelDownloaded
        self.pauseSeconds = pauseSeconds

    def synthesize(
        self, request: SynthesisRequest, device: DeviceInfo, callbacks: SynthesisCallbacks
    ) -> AudioClip:
        chunks = splitIntoChunks(request.text, request.language)
        if not chunks:
            raise ValueError(tr("errorEmptyScript"))
        if not request.referencePath.is_file():
            raise FileNotFoundError(tr("errorMissingReference", path=request.referencePath))
        self.ensureLoaded(device, callbacks)
        self.checkCancelled(callbacks)
        callbacks.onStatus(tr("statusAnalyzingVoice"))
        self.engine.prepareVoice(request.referencePath)
        pieces = self.speakChunks(chunks, request, callbacks)
        rate = self.engine.sampleRate
        return AudioClip(audioFileService.joinWithPauses(pieces, rate, self.pauseSeconds), rate)

    def ensureLoaded(self, device: DeviceInfo, callbacks: SynthesisCallbacks) -> None:
        if self.engine.isLoaded:
            return
        if self.isModelDownloaded():
            callbacks.onStatus(tr("statusLoadingModel", device=describeDevice(device)))
        else:
            callbacks.onStatus(tr("statusDownloadingModel"))
        self.engine.load(device)

    def speakChunks(
        self, chunks: list[str], request: SynthesisRequest, callbacks: SynthesisCallbacks
    ) -> list[np.ndarray]:
        total = len(chunks)
        pieces: list[np.ndarray] = []
        callbacks.onProgress(0, total)
        for index, chunk in enumerate(chunks):
            self.checkCancelled(callbacks)
            callbacks.onStatus(tr("statusGeneratingSentence", index=index + 1, total=total))
            pieces.append(self.engine.speak(chunk, request.language, request.speed))
            callbacks.onProgress(index + 1, total)
        return pieces

    def checkCancelled(self, callbacks: SynthesisCallbacks) -> None:
        if callbacks.isCancelled():
            raise SynthesisCancelled()


def describeFailure(error: BaseException) -> str:
    """A failure message that says what to do, with the technical detail last."""
    text = str(error) or type(error).__name__
    lowered = text.lower()
    if "out of memory" in lowered:
        return tr("failureOutOfMemory", detail=text)
    networkWords = ("connection", "timed out", "urlopen", "name resolution", "ssl", "http")
    if any(word in lowered for word in networkWords):
        return tr("failureDownload", detail=text)
    if isinstance(error, ImportError):
        return tr("failureMissingPackage", detail=text)
    if isinstance(error, (ValueError, FileNotFoundError)):
        return text
    return f"{type(error).__name__}: {text}"
