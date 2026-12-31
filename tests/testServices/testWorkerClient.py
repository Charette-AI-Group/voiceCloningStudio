"""Tests for the engine worker client, with a stand-in for the worker process."""

from __future__ import annotations

import json

import numpy as np
import pytest
import soundfile

from voiceCloningStudio import appConfig
from voiceCloningStudio.models.voiceModels import DeviceInfo
from voiceCloningStudio.services.voiceCloning.engines import engineCatalog
from voiceCloningStudio.services.voiceCloning.engines.workerClient import (
    WorkerEngine,
    WorkerError,
)


class FakeStdin:
    def __init__(self, process: FakeProcess) -> None:
        self.process = process
        self.buffer = ""

    def write(self, text: str) -> None:
        self.buffer += text

    def flush(self) -> None:
        for line in self.buffer.splitlines():
            self.process.answer(json.loads(line))
        self.buffer = ""


class FakeStdout:
    def __init__(self) -> None:
        self.lines: list[str] = []

    def readline(self) -> str:
        return self.lines.pop(0) if self.lines else ""


class FakeProcess:
    """Answers like engines/common/workerProtocol.py; failWith makes speak fail."""

    def __init__(self, command, **options) -> None:
        self.command = command
        self.environment = options["env"]
        self.stdin = FakeStdin(self)
        self.stdout = FakeStdout()
        self.requests: list[dict] = []
        self.failWith: str | None = None
        self.exitCode: int | None = None
        self.send({"event": "ready"})

    def send(self, message: dict) -> None:
        self.stdout.lines.append(json.dumps(message) + "\n")

    def answer(self, request: dict) -> None:
        self.requests.append(request)
        if request["command"] == "quit":
            self.exitCode = 0
            return
        if request["command"] == "speak":
            if self.failWith:
                self.send({"id": request["id"], "ok": False, "error": self.failWith})
                return
            soundfile.write(request["output"], np.full(48, 0.25, dtype=np.float32), 16000)
        self.send({"event": "status", "message": f"did {request['command']}"})
        self.send({"id": request["id"], "ok": True, "sampleRate": 16000})

    def poll(self):
        return self.exitCode

    def wait(self, timeout=None) -> int:
        return self.exitCode or 0

    def kill(self) -> None:
        self.exitCode = -9


@pytest.fixture
def installed(tmp_path, monkeypatch):
    monkeypatch.setattr(appConfig, "enginesDir", tmp_path / "engines")
    monkeypatch.setattr(appConfig, "engineLogsDir", tmp_path / "logs")
    python = engineCatalog.venvPython("zonos")
    python.parent.mkdir(parents=True)
    python.write_text("")
    engineCatalog.installedMarker("zonos").write_text("today")


def makeEngine() -> tuple[WorkerEngine, list[FakeProcess]]:
    processes: list[FakeProcess] = []

    def factory(command, **options):
        processes.append(FakeProcess(command, **options))
        return processes[-1]

    return WorkerEngine("zonos", factory), processes


def testLoadsPreparesAndSpeaksThroughTheWorker(installed, referenceWav) -> None:
    engine, processes = makeEngine()
    statuses: list[str] = []
    engine.statusListener = statuses.append

    engine.load(DeviceInfo("cuda", "Card"))
    engine.prepareVoice(referenceWav)
    samples = engine.speak("Bonjour.", "fr", 1.1)

    process = processes[0]
    assert process.command[0].endswith("python.exe")
    assert process.command[-1].endswith("worker.py")
    assert [r["command"] for r in process.requests] == ["load", "prepare", "speak"]
    assert process.requests[0]["device"] == "cuda:0"
    assert process.requests[2]["language"] == "fr" and process.requests[2]["speed"] == 1.1
    assert engine.isLoaded and engine.sampleRate == 16000
    assert len(samples) == 48
    assert statuses == ["did load", "did prepare", "did speak"]


def testAWorkerFailureBecomesAnError(installed, referenceWav) -> None:
    engine, processes = makeEngine()
    engine.load(DeviceInfo("cpu"))
    processes[0].failWith = "CUDA out of memory"

    with pytest.raises(WorkerError, match="out of memory"):
        engine.speak("Hello.", "en", 1.0)


def testAWorkerThatDiesIsExplained(installed) -> None:
    engine, processes = makeEngine()
    engine.load(DeviceInfo("cpu"))
    processes[0].stdout.lines.clear()
    processes[0].answer = lambda request: None

    with pytest.raises(WorkerError, match="stopped unexpectedly"):
        engine.prepareVoice(appConfig.workingDir / "x.wav")


def testUnloadEndsTheProcess(installed) -> None:
    engine, processes = makeEngine()
    engine.load(DeviceInfo("cpu"))

    engine.unload()

    assert processes[0].requests[-1]["command"] == "quit"
    assert not engine.isLoaded


def testAnEngineThatIsNotInstalledSaysSo(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(appConfig, "enginesDir", tmp_path / "engines")
    engine, processes = makeEngine()

    with pytest.raises(WorkerError, match="not installed"):
        engine.load(DeviceInfo("cpu"))
    assert processes == []
