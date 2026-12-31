"""Talking to an engine worker: a separate Python process per extra voice model.

Implements the same engine interface as XttsEngine (load, prepareVoice, speak),
so SynthesisService splits, speaks, and joins the same way for every model.
The protocol is described in engines/common/workerProtocol.py.
"""

from __future__ import annotations

import json
import logging
import os
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import IO, Any

import numpy as np

from voiceCloningStudio import appConfig
from voiceCloningStudio.models.voiceModels import DeviceInfo
from voiceCloningStudio.services.languageService import tr
from voiceCloningStudio.services.voiceCloning import audioFileService, modelCacheService
from voiceCloningStudio.services.voiceCloning.engines import engineCatalog

logger = logging.getLogger(__name__)

quitTimeoutSeconds = 10
ProcessFactory = Callable[..., Any]


class WorkerError(Exception):
    """The worker reported a failure, or stopped unexpectedly."""


class WorkerEngine:
    def __init__(self, engineId: str, processFactory: ProcessFactory = subprocess.Popen) -> None:
        self.engineId = engineId
        self.processFactory = processFactory
        self.process: Any = None
        self.loaded = False
        self.rate = 24000
        self.requestId = 0
        self.statusListener: Callable[[str], None] | None = None

    @property
    def isLoaded(self) -> bool:
        return self.loaded and self.process is not None and self.process.poll() is None

    @property
    def sampleRate(self) -> int:
        return self.rate

    def logFile(self) -> Path:
        return appConfig.engineLogsDir / f"{self.engineId}-worker.log"

    def start(self) -> None:
        engineCatalog.syncWorkerScripts(self.engineId)
        appConfig.engineLogsDir.mkdir(parents=True, exist_ok=True)
        extraEnv = {"PYTHONUNBUFFERED": "1"}
        if self.engineId != "xttsGpu":
            # Extra-engine setup already fetched the model files; offline, a missing
            # file fails at once instead of hanging on a dropped connection.
            extraEnv["HF_HUB_OFFLINE"] = "1"
            extraEnv["TRANSFORMERS_OFFLINE"] = "1"
        environment = modelCacheService.workerEnvironment(dict(os.environ, **extraEnv))
        ffmpeg = audioFileService.findFfmpeg()
        if ffmpeg is not None:  # Some engines decode audio through ffmpeg on the PATH.
            environment["PATH"] = str(Path(ffmpeg).parent) + os.pathsep + environment["PATH"]
        self.stderr: IO[str] = self.logFile().open("a", encoding="utf-8")
        self.process = self.processFactory(
            [str(engineCatalog.venvPython(self.engineId)), "-u",
             str(engineCatalog.workerScript(self.engineId))],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.stderr,
            text=True, encoding="utf-8", env=environment,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        self.readReply(None)

    def load(self, device: DeviceInfo) -> None:
        if not engineCatalog.isInstalled(self.engineId):
            raise WorkerError(tr("engineNotInstalled", name=self.displayName()))
        if self.process is None or self.process.poll() is not None:
            self.start()
        reply = self.request({"command": "load", "device": device.torchDevice})
        self.rate = int(reply.get("sampleRate", self.rate))
        self.loaded = True

    def prepareVoice(self, referencePath: Path) -> None:
        self.request({"command": "prepare", "reference": str(referencePath)})

    def speak(self, text: str, language: str, speed: float) -> np.ndarray:
        appConfig.workingDir.mkdir(parents=True, exist_ok=True)
        output = appConfig.workingDir / f"{self.engineId}-sentence.wav"
        reply = self.request({
            "command": "speak", "text": text, "language": language,
            "speed": speed, "output": str(output),
        })
        self.rate = int(reply.get("sampleRate", self.rate))
        clip = audioFileService.loadAudio(output)
        return clip.samples

    def request(self, message: dict[str, Any]) -> dict[str, Any]:
        self.requestId += 1
        message = {"id": self.requestId, **message}
        try:
            self.process.stdin.write(json.dumps(message) + "\n")
            self.process.stdin.flush()
        except (OSError, ValueError, AttributeError) as error:
            raise WorkerError(self.stoppedMessage()) from error
        return self.readReply(self.requestId)

    def readReply(self, requestId: int | None) -> dict[str, Any]:
        """Read until the reply (or, at start-up, the ready event), passing status on."""
        while True:
            line = self.process.stdout.readline()
            if not line:
                raise WorkerError(self.stoppedMessage())
            try:
                message = json.loads(line)
            except json.JSONDecodeError:
                logger.debug("%s worker: %s", self.engineId, line.rstrip())
                continue
            if message.get("event") == "status" and self.statusListener is not None:
                self.statusListener(str(message.get("message", "")))
            elif message.get("event") == "ready" and requestId is None:
                return message
            elif requestId is not None and message.get("id") == requestId:
                if not message.get("ok"):
                    logger.error("%s worker failed:\n%s", self.engineId, message.get("detail"))
                    raise WorkerError(str(message.get("error")))
                return message

    def stoppedMessage(self) -> str:
        return tr("engineStopped", name=self.displayName(), log=self.logFile())

    def displayName(self) -> str:
        if self.engineId == "xttsGpu":
            return engineCatalog.findEngine(engineCatalog.defaultEngineId).displayName
        return engineCatalog.findEngine(self.engineId).displayName

    def unload(self) -> None:
        """Stop the worker, which frees the graphics card memory it held."""
        process, self.process = self.process, None
        self.loaded = False
        if process is None:
            return
        try:
            if process.poll() is None:
                process.stdin.write(json.dumps({"id": 0, "command": "quit"}) + "\n")
                process.stdin.flush()
                process.wait(timeout=quitTimeoutSeconds)
        except (OSError, ValueError, subprocess.TimeoutExpired):
            process.kill()
        stderr = getattr(self, "stderr", None)
        if stderr is not None:
            stderr.close()
