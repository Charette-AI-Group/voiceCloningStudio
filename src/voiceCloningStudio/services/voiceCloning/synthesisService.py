"""Turning a script into one clip: split it, speak each piece, join the pieces."""

from __future__ import annotations

import dataclasses
import logging
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import numpy as np

from voiceCloningStudio import appConfig
from voiceCloningStudio.models.voiceModels import AudioClip, DeviceInfo, SynthesisRequest
from voiceCloningStudio.services.languageService import tr
from voiceCloningStudio.services.voiceCloning import (
    audioFileService,
    spokenLanguageService,
    voiceFolderService,
    xttsEngine,
)
from voiceCloningStudio.services.voiceCloning.deviceService import describeDevice
from voiceCloningStudio.services.voiceCloning.engines import engineCatalog
from voiceCloningStudio.services.voiceCloning.engines.workerClient import (
    WorkerEngine,
    WorkerError,
)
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


EngineFactory = Callable[[str], SpeechEngine]


def makeEngine(engineId: str) -> SpeechEngine:
    """XTTS runs in the app; every other model runs in its own worker process."""
    if engineId == engineCatalog.defaultEngineId:
        return xttsEngine.XttsEngine()
    return WorkerEngine(engineId)


@dataclass
class SynthesisCallbacks:
    onStatus: Callable[[str], None]
    onProgress: Callable[[int, int], None]
    isCancelled: Callable[[], bool]


class SynthesisService:
    """Owns the engines, so a model loads once and stays loaded between runs.

    Only the model in use stays loaded: switching models unloads the previous
    one first, so two never compete for the graphics card's memory.
    """

    def __init__(
        self,
        engine: SpeechEngine | None = None,
        isModelDownloaded: Callable[[], bool] = xttsEngine.isModelDownloaded,
        pauseSeconds: float = appConfig.sentencePauseSeconds,
        engineFactory: EngineFactory = makeEngine,
    ) -> None:
        self.engines: dict[str, SpeechEngine] = {}
        if engine is not None:
            self.engines[engineCatalog.defaultEngineId] = engine
        self.engineFactory = engineFactory
        self.engineId = engineCatalog.defaultEngineId
        self.activeEngineKey = engineCatalog.defaultEngineId
        self.loadedDevice = ""
        self.isModelDownloaded = isModelDownloaded
        self.pauseSeconds = pauseSeconds

    @property
    def engine(self) -> SpeechEngine:
        return self.engineFor(self.activeEngineKey)

    def engineFor(self, engineId: str) -> SpeechEngine:
        if engineId not in self.engines:
            self.engines[engineId] = self.engineFactory(engineId)
        return self.engines[engineId]

    def engineKeyFor(self, engineId: str, device: DeviceInfo) -> str:
        if engineId == engineCatalog.defaultEngineId and device.useGpuWorker:
            return "xttsGpu"
        return engineId

    def useEngine(self, engineId: str, device: DeviceInfo | None = None) -> SpeechEngine:
        key = self.engineKeyFor(engineId, device) if device is not None else engineId
        if key != self.activeEngineKey:
            self.unloadAll()
            self.activeEngineKey = key
            self.loadedDevice = ""
        self.engineId = engineId
        return self.engine

    def unloadAll(self) -> None:
        for engine in self.engines.values():
            unload = getattr(engine, "unload", None)
            if unload is not None and engine.isLoaded:
                unload()

    def shutdown(self) -> None:
        """Stop worker processes; called when the window closes."""
        for engine in self.engines.values():
            if isinstance(engine, WorkerEngine):
                engine.unload()

    def synthesize(
        self, request: SynthesisRequest, device: DeviceInfo, callbacks: SynthesisCallbacks
    ) -> AudioClip:
        originalPath = request.referencePath
        since = (
            request.referenceMark if request.referenceMark is not None
            else voiceFolderService.mark()
        )
        request = dataclasses.replace(
            request, referencePath=voiceFolderService.followPath(request.referencePath, since))
        # Quebec French is split as French.
        chunks = splitIntoChunks(
            request.text, spokenLanguageService.engineLanguage(request.language))
        if not chunks:
            raise ValueError(tr("errorEmptyScript"))
        if not request.referencePath.is_file():
            raise FileNotFoundError(tr("errorMissingReference", path=request.referencePath))
        self.useEngine(request.engineId, device)
        self.ensureLoaded(device, callbacks)
        self.checkCancelled(callbacks)
        callbacks.onStatus(tr("statusAnalyzingVoice"))
        # The original path may have moved while the model was loading.
        request = dataclasses.replace(
            request, referencePath=voiceFolderService.followPath(originalPath, since))
        self.engine.prepareVoice(request.referencePath)
        pieces = self.speakChunks(chunks, request, callbacks)
        rate = self.engine.sampleRate
        return AudioClip(audioFileService.joinWithPauses(pieces, rate, self.pauseSeconds), rate)

    def ensureLoaded(self, device: DeviceInfo, callbacks: SynthesisCallbacks) -> None:
        engine = self.engine
        if isinstance(engine, WorkerEngine):
            engine.statusListener = callbacks.onStatus
        if engine.isLoaded and self.loadedDevice == device.torchDevice:
            return
        if engine.isLoaded:
            self.unloadAll()
            self.loadedDevice = ""
        name = engineCatalog.findEngine(self.engineId).displayName
        if self.engineId != engineCatalog.defaultEngineId:
            callbacks.onStatus(tr("statusStartingEngine", name=name, device=describeDevice(device)))
        elif self.isModelDownloaded():
            callbacks.onStatus(tr("statusLoadingModel", device=describeDevice(device)))
        else:
            callbacks.onStatus(tr("statusDownloadingModel"))
        engine.load(device)
        self.loadedDevice = device.torchDevice

    def modelLanguage(self, request: SynthesisRequest) -> str:
        """Quebec French goes to F5-TTS as it is; other models are asked for French."""
        engineId = request.engineId or self.engineId
        if spokenLanguageService.usesQuebecModel(request.language, engineId):
            return request.language
        return spokenLanguageService.engineLanguage(request.language)

    def speakChunks(
        self, chunks: list[str], request: SynthesisRequest, callbacks: SynthesisCallbacks
    ) -> list[np.ndarray]:
        total = len(chunks)
        pieces: list[np.ndarray] = []
        callbacks.onProgress(0, total)
        for index, chunk in enumerate(chunks):
            self.checkCancelled(callbacks)
            callbacks.onStatus(tr("statusGeneratingSentence", index=index + 1, total=total))
            pieces.append(self.engine.speak(chunk, self.modelLanguage(request), request.speed))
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
    if isinstance(error, (ValueError, FileNotFoundError, WorkerError)):
        return text
    return f"{type(error).__name__}: {text}"
