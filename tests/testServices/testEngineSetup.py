"""Tests for installing an engine, without running uv or touching the network."""

from __future__ import annotations

import io

import pytest

from voiceCloningStudio import appConfig
from voiceCloningStudio.models.voiceModels import SetupStep
from voiceCloningStudio.services.voiceCloning.engines import engineCatalog, engineSetup
from voiceCloningStudio.services.voiceCloning.engines.engineSetup import (
    Runner,
    SetupCallbacks,
    SetupCancelled,
    SetupError,
)


@pytest.fixture(autouse=True)
def enginesHere(tmp_path, monkeypatch):
    for name, folder in (("enginesDir", "engines"), ("engineDownloadsDir", "downloads"),
                         ("engineLogsDir", "logs")):
        monkeypatch.setattr(appConfig, name, tmp_path / folder)
    monkeypatch.setattr(engineSetup, "retryWaitSeconds", 0.0)
    monkeypatch.setattr(engineSetup, "findUv", lambda: "uv.exe")


class Recorder:
    def __init__(self) -> None:
        self.steps: list[tuple[int, int, str]] = []
        self.lines: list[str] = []
        self.cancel = False

    @property
    def callbacks(self) -> SetupCallbacks:
        return SetupCallbacks(
            onStep=lambda *step: self.steps.append(step),
            onLine=self.lines.append,
            isCancelled=lambda: self.cancel,
        )


class FakeRunner:
    def __init__(self) -> None:
        self.ran: list[SetupStep] = []

    def runStep(self, step: SetupStep) -> None:
        self.ran.append(step)


def testEveryStepRunsThenTheEngineCountsAsInstalled() -> None:
    recorder, runner = Recorder(), FakeRunner()

    engineSetup.runSetup("zonos", recorder.callbacks, runner)

    steps = engineCatalog.setupSteps("zonos")
    assert runner.ran == list(steps)
    assert [step[:2] for step in recorder.steps] == [(i, len(steps)) for i in
                                                    range(1, len(steps) + 1)]
    assert engineCatalog.installedMarker("zonos").is_file()


def testCancellingStopsBeforeTheNextStep() -> None:
    recorder, runner = Recorder(), FakeRunner()
    recorder.cancel = True

    with pytest.raises(SetupCancelled):
        engineSetup.runSetup("zonos", recorder.callbacks, runner)
    assert runner.ran == []
    assert not engineCatalog.installedMarker("zonos").exists()


def testAFailingCommandIsRetriedThenExplained(monkeypatch) -> None:
    recorder = Recorder()
    runner = Runner("zonos", recorder.callbacks)
    exitCodes = iter([1, 1, 0])
    commands: list[list[str]] = []
    monkeypatch.setattr(runner, "runCommand", lambda command: commands.append(command) or
                        next(exitCodes))

    runner.runStep(SetupStep("setupStepPackages", "pip", ("{downloads}/torch.whl", "zonos")))

    assert len(commands) == 3
    assert commands[0][:3] == ["uv.exe", "pip", "install"]
    assert commands[0][-2:] == [f"{appConfig.engineDownloadsDir.as_posix()}/torch.whl", "zonos"]

    monkeypatch.setattr(runner, "runCommand", lambda command: 2)
    with pytest.raises(SetupError, match="several tries"):
        runner.runStep(SetupStep("setupStepPackages", "pip", ("zonos",)))


class FakeResponse(io.BytesIO):
    def __init__(self, data: bytes, status: int, total: int) -> None:
        super().__init__(data)
        self.status = status
        self.headers = {"Content-Length": str(total)}

    def __enter__(self):
        return self

    def __exit__(self, *args) -> None:
        self.close()


def testADownloadResumesWhereItStopped(monkeypatch) -> None:
    payload = b"0123456789" * 1000
    ranges: list[str | None] = []

    def fakeOpen(request, timeout):
        ranges.append(request.get_header("Range"))
        if len(ranges) == 1:
            raise OSError("connection dropped")
        start = int(request.get_header("Range")[6:-1]) if request.get_header("Range") else 0
        return FakeResponse(payload[start:], 206 if start else 200, len(payload) - start)

    target = appConfig.engineDownloadsDir / "torch.whl"
    target.parent.mkdir(parents=True)
    target.with_name("torch.whl.part").write_bytes(payload[:4000])
    monkeypatch.setattr(engineSetup.urllib.request, "urlopen", fakeOpen)
    runner = Runner("zonos", Recorder().callbacks)

    step = SetupStep("setupStepDownloadTorch", "download", ("https://x/t.whl", "torch.whl"))
    runner.runStep(step)

    assert ranges == ["bytes=4000-", "bytes=4000-"]
    assert target.read_bytes() == payload
    assert not target.with_name("torch.whl.part").exists()


def testAnArchiveIsUnpackedNextToTheWorker() -> None:
    import zipfile

    appConfig.engineDownloadsDir.mkdir(parents=True)
    with zipfile.ZipFile(appConfig.engineDownloadsDir / "code.zip", "w") as bundle:
        bundle.writestr("Zonos-abc/zonos/__init__.py", "")
    runner = Runner("zonos", Recorder().callbacks)

    runner.runStep(SetupStep("setupStepPackages", "extractZip", ("code.zip", "source")))

    unpacked = engineCatalog.engineDir("zonos") / "source" / "Zonos-abc" / "zonos"
    assert (unpacked / "__init__.py").is_file()


def testABrokenArchiveIsDiscardedSoItDownloadsAgain() -> None:
    appConfig.engineDownloadsDir.mkdir(parents=True)
    archive = appConfig.engineDownloadsDir / "code.zip"
    archive.write_bytes(b"cut short")
    runner = Runner("zonos", Recorder().callbacks)

    with pytest.raises(SetupError):
        runner.runStep(SetupStep("setupStepPackages", "extractZip", ("code.zip", "source")))
    assert not archive.exists()
