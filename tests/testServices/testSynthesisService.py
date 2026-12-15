"""Tests for turning a script into one clip, with a stand-in engine."""

from __future__ import annotations

import pytest

from voiceCloningStudio.models.voiceModels import DeviceInfo, SynthesisRequest
from voiceCloningStudio.services import languageService
from voiceCloningStudio.services.voiceCloning.synthesisService import (
    SynthesisCallbacks,
    SynthesisCancelled,
    SynthesisService,
    describeFailure,
)

cpu = DeviceInfo("cpu")


class Recorder:
    def __init__(self, cancelWhen=lambda: False) -> None:
        self.statuses: list[str] = []
        self.progress: list[tuple[int, int]] = []
        self.callbacks = SynthesisCallbacks(
            onStatus=self.statuses.append,
            onProgress=lambda done, total: self.progress.append((done, total)),
            isCancelled=cancelWhen,
        )


def testSpeaksEachSentenceAndJoinsThem(fakeEngine, referenceWav) -> None:
    service = SynthesisService(fakeEngine, isModelDownloaded=lambda: True, pauseSeconds=0.1)
    recorder = Recorder()

    request = SynthesisRequest("Un. Deux.", "fr", referenceWav, 1.2)
    clip = service.synthesize(request, cpu, recorder.callbacks)

    assert fakeEngine.spoken == [("Un.", "fr", 1.2), ("Deux.", "fr", 1.2)]
    assert len(clip.samples) == 50 + 10 + 50
    assert clip.sampleRate == fakeEngine.sampleRate
    assert recorder.progress == [(0, 2), (1, 2), (2, 2)]
    assert any("Loading the voice model" in status for status in recorder.statuses)
    assert fakeEngine.voices == [referenceWav]


def testFirstRunSaysTheModelIsDownloading(fakeEngine, referenceWav) -> None:
    service = SynthesisService(fakeEngine, isModelDownloaded=lambda: False)
    recorder = Recorder()

    service.synthesize(SynthesisRequest("Hi.", "en", referenceWav), cpu, recorder.callbacks)

    assert any("Downloading" in status and "2 GB" in status for status in recorder.statuses)


def testTheModelLoadsOnlyOnce(fakeEngine, referenceWav) -> None:
    service = SynthesisService(fakeEngine, isModelDownloaded=lambda: True)
    for _ in range(2):
        service.synthesize(SynthesisRequest("Hi.", "en", referenceWav), cpu, Recorder().callbacks)

    assert fakeEngine.loadCount == 1


def testCancelStopsBetweenSentences(fakeEngine, referenceWav) -> None:
    service = SynthesisService(fakeEngine, isModelDownloaded=lambda: True)
    recorder = Recorder(cancelWhen=lambda: len(fakeEngine.spoken) >= 1)

    with pytest.raises(SynthesisCancelled):
        service.synthesize(SynthesisRequest("A. B. C.", "en", referenceWav), cpu,
                           recorder.callbacks)
    assert len(fakeEngine.spoken) == 1


def testEmptyScriptAndMissingReferenceAreRefused(fakeEngine, referenceWav, tmp_path) -> None:
    service = SynthesisService(fakeEngine, isModelDownloaded=lambda: True)

    with pytest.raises(ValueError, match="empty"):
        service.synthesize(SynthesisRequest("  ", "en", referenceWav), cpu, Recorder().callbacks)
    with pytest.raises(FileNotFoundError):
        missing = SynthesisRequest("Hi.", "en", tmp_path / "gone.wav")
        service.synthesize(missing, cpu, Recorder().callbacks)


def testFailuresSayWhatToDo() -> None:
    assert "ran out of memory" in describeFailure(RuntimeError("CUDA out of memory."))
    assert "internet" in describeFailure(OSError("Connection reset by peer"))
    assert "setupEnv.cmd" in describeFailure(ImportError("No module named TTS"))
    assert describeFailure(KeyError("x")).startswith("KeyError")



def testFrenchScriptsAreSplitWithFrenchRules(fakeEngine, referenceWav) -> None:
    service = SynthesisService(fakeEngine, isModelDownloaded=lambda: True)

    request = SynthesisRequest("M. Roy arrive. Bonjour !", "fr", referenceWav)
    service.synthesize(request, cpu, Recorder().callbacks)

    assert fakeEngine.spoken == [("M. Roy arrive.", "fr", 1.0), ("Bonjour !", "fr", 1.0)]


def testStatusMessagesFollowTheInterfaceLanguage(fakeEngine, referenceWav) -> None:
    languageService.setLanguage(languageService.french, persist=False)
    service = SynthesisService(fakeEngine, isModelDownloaded=lambda: False)
    recorder = Recorder()

    service.synthesize(SynthesisRequest("Un.", "fr", referenceWav), cpu, recorder.callbacks)

    assert any("Téléchargement du modèle" in status for status in recorder.statuses)
    assert any("Génération de la phrase 1 sur 1" in status for status in recorder.statuses)


class UnloadableEngine:
    def __init__(self, engineId: str) -> None:
        from conftest import FakeEngine

        self.engineId = engineId
        self.inner = FakeEngine()
        self.unloadCount = 0

    @property
    def isLoaded(self) -> bool:
        return self.inner.isLoaded

    @property
    def sampleRate(self) -> int:
        return self.inner.sampleRate

    def load(self, device) -> None:
        self.inner.load(device)

    def prepareVoice(self, referencePath) -> None:
        self.inner.prepareVoice(referencePath)

    def speak(self, text, language, speed):
        return self.inner.speak(text, language, speed)

    def unload(self) -> None:
        self.unloadCount += 1
        self.inner.isLoaded = False


def testEachRequestUsesItsModelAndOnlyOneStaysLoaded(referenceWav) -> None:
    made: dict[str, UnloadableEngine] = {}

    def factory(engineId: str) -> UnloadableEngine:
        made[engineId] = UnloadableEngine(engineId)
        return made[engineId]

    service = SynthesisService(isModelDownloaded=lambda: True, pauseSeconds=0.0,
                               engineFactory=factory)
    recorder = Recorder()

    service.synthesize(SynthesisRequest("One.", "en", referenceWav), cpu, recorder.callbacks)
    service.synthesize(SynthesisRequest("Deux.", "fr", referenceWav, engineId="zonos"), cpu,
                       recorder.callbacks)

    assert made["xtts"].inner.spoken == [("One.", "en", 1.0)]
    assert made["zonos"].inner.spoken == [("Deux.", "fr", 1.0)]
    assert made["xtts"].unloadCount == 1 and not made["xtts"].isLoaded
    assert made["zonos"].isLoaded
    assert any("Starting Zonos" in status for status in recorder.statuses)
