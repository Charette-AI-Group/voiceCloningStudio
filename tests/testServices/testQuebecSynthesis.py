"""Quebec French in the synthesis service: split as French, sent as the model needs."""

from __future__ import annotations

from voiceCloningStudio.models.voiceModels import DeviceInfo, SynthesisRequest
from voiceCloningStudio.services.voiceCloning.synthesisService import (
    SynthesisCallbacks,
    SynthesisService,
)

cpu = DeviceInfo("cpu")
callbacks = SynthesisCallbacks(
    onStatus=lambda _text: None, onProgress=lambda _done, _total: None,
    isCancelled=lambda: False,
)


def testQuebecFrenchIsSplitWithTheFrenchAbbreviations(fakeEngine, referenceWav) -> None:
    service = SynthesisService(fakeEngine, isModelDownloaded=lambda: True, pauseSeconds=0.0)
    service.synthesize(
        SynthesisRequest("Bonjour M. Roy. Ça va?", "fr-ca", referenceWav), cpu, callbacks)
    assert fakeEngine.spoken == [("Bonjour M. Roy.", "fr", 1.0), ("Ça va?", "fr", 1.0)]


def testF5IsAskedForQuebecFrench(fakeEngine, referenceWav) -> None:
    service = SynthesisService(
        None, isModelDownloaded=lambda: True, pauseSeconds=0.0,
        engineFactory=lambda _engineId: fakeEngine)
    service.synthesize(
        SynthesisRequest("Bonjour.", "fr-ca", referenceWav, engineId="f5tts"), cpu, callbacks)
    assert fakeEngine.spoken == [("Bonjour.", "fr-ca", 1.0)]


def testOtherModelsAreAskedForFrench(fakeEngine, referenceWav) -> None:
    service = SynthesisService(
        None, isModelDownloaded=lambda: True, pauseSeconds=0.0,
        engineFactory=lambda _engineId: fakeEngine)
    service.synthesize(
        SynthesisRequest("Bonjour.", "fr-ca", referenceWav, engineId="zonos"), cpu, callbacks)
    assert fakeEngine.spoken == [("Bonjour.", "fr", 1.0)]
