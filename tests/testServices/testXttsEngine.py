"""Tests for the parts of the XTTS engine that need no model."""

from __future__ import annotations

import pytest

from voiceCloningStudio.services.voiceCloning import xttsEngine
from voiceCloningStudio.services.voiceCloning.xttsEngine import XttsEngine


def testModelDirectoryFollowsTtsHome(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("TTS_HOME", str(tmp_path))

    folder = xttsEngine.modelDirectory("tts_models/multilingual/multi-dataset/xtts_v2")

    assert folder == tmp_path / "tts" / "tts_models--multilingual--multi-dataset--xtts_v2"
    assert not xttsEngine.isModelDownloaded("tts_models/multilingual/multi-dataset/xtts_v2")


def testAnUnloadedEngineRefusesToSpeak() -> None:
    engine = XttsEngine()

    assert not engine.isLoaded
    assert engine.sampleRate == 24000
    with pytest.raises(RuntimeError):
        engine.speak("Hello.", "en", 1.0)


def testReferenceLoaderNeedsNoTorchcodec(referenceWav) -> None:
    pytest.importorskip("torchaudio")

    audio = xttsEngine.loadReferenceAudio(str(referenceWav), 22050)

    assert tuple(audio.shape) == (1, 8 * 22050)
    assert float(audio.abs().max()) <= 1.0
