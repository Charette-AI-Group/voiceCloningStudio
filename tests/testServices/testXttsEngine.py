"""Tests for the parts of the XTTS engine that need no model."""

from __future__ import annotations

import pytest

from voiceCloningStudio.services.voiceCloning import xttsEngine
from voiceCloningStudio.services.voiceCloning.xttsEngine import XttsEngine


def testModelIsFoundInTheHuggingFaceCache(tmp_path) -> None:
    pytest.importorskip("huggingface_hub")
    assert not xttsEngine.isModelDownloaded("tts-hub/XTTS-v2", cacheDir=tmp_path)

    repo = tmp_path / "models--tts-hub--XTTS-v2"
    (repo / "refs").mkdir(parents=True)
    (repo / "refs" / "main").write_text("abc123", encoding="utf-8")
    snapshot = repo / "snapshots" / "abc123"
    snapshot.mkdir(parents=True)
    (snapshot / "model.pth").write_bytes(b"weights")

    assert xttsEngine.isModelDownloaded("tts-hub/XTTS-v2", cacheDir=tmp_path)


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
