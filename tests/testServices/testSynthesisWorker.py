"""Tests for the background generation thread."""

from __future__ import annotations

from voiceCloningStudio.models.voiceModels import AudioClip, DeviceInfo, SynthesisRequest
from voiceCloningStudio.services.voiceCloning.synthesisService import SynthesisService
from voiceCloningStudio.services.voiceCloning.synthesisWorker import SynthesisWorker

cpu = DeviceInfo("cpu", "CPU")


def makeWorker(engine, referenceWav, text: str = "One. Two.") -> SynthesisWorker:
    service = SynthesisService(engine, isModelDownloaded=lambda: True)
    return SynthesisWorker(service, SynthesisRequest(text, "en", referenceWav), cpu)


def testWorkerDeliversTheClip(qtbot, fakeEngine, referenceWav) -> None:
    worker = makeWorker(fakeEngine, referenceWav)

    with qtbot.waitSignal(worker.succeeded, timeout=5000) as blocker:
        worker.start()
    worker.wait()

    assert isinstance(blocker.args[0], AudioClip)


def testWorkerReportsAFailureInPlainWords(qtbot, fakeEngine, referenceWav) -> None:
    fakeEngine.failWith = RuntimeError("CUDA out of memory.")
    worker = makeWorker(fakeEngine, referenceWav)

    with qtbot.waitSignal(worker.failed, timeout=5000) as blocker:
        worker.start()
    worker.wait()

    assert "ran out of memory" in blocker.args[0]


def testWorkerHonoursCancel(qtbot, fakeEngine, referenceWav) -> None:
    worker = makeWorker(fakeEngine, referenceWav)
    worker.requestCancel()

    with qtbot.waitSignal(worker.cancelled, timeout=5000):
        worker.start()
    worker.wait()

    assert fakeEngine.spoken == []
