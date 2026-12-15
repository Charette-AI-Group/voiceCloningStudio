"""Tests for reading, writing, and combining audio."""

from __future__ import annotations

import numpy as np
import pytest
import soundfile

from voiceCloningStudio.models.voiceModels import AudioClip
from voiceCloningStudio.services.voiceCloning import audioFileService
from voiceCloningStudio.services.voiceCloning.audioFileService import (
    AudioFileError,
    exportAudio,
    findFfmpeg,
    formatDuration,
    isSilent,
    joinWithPauses,
    loadAudio,
    peakLevel,
    referenceAdvice,
    saveWav,
)


def testWavRoundTrip(tmp_path, toneClip) -> None:
    path = saveWav(toneClip(1.0), tmp_path / "nested" / "tone.wav")
    loaded = loadAudio(path)

    assert loaded.sampleRate == 24000
    assert loaded.durationSeconds == pytest.approx(1.0, abs=1e-3)
    assert peakLevel(loaded.samples) == pytest.approx(0.5, abs=0.01)


def testStereoBecomesMono(tmp_path) -> None:
    path = tmp_path / "stereo.wav"
    soundfile.write(str(path), np.full((1600, 2), 0.25, dtype=np.float32), 16000)

    loaded = loadAudio(path)

    assert loaded.samples.ndim == 1
    assert len(loaded.samples) == 1600


def testMissingFileIsExplained(tmp_path) -> None:
    with pytest.raises(AudioFileError, match="does not exist"):
        loadAudio(tmp_path / "nothing.wav")


def testUnreadableFileWithoutFfmpegIsExplained(tmp_path, monkeypatch) -> None:
    path = tmp_path / "voice.m4a"
    path.write_bytes(b"not audio at all")
    monkeypatch.setattr(audioFileService, "findFfmpeg", lambda: None)

    with pytest.raises(AudioFileError, match="ffmpeg"):
        loadAudio(path)


def testJoinWithPausesInsertsSilence() -> None:
    joined = joinWithPauses([np.ones(10), np.ones(5)], sampleRate=100, pauseSeconds=0.1)

    assert len(joined) == 25
    assert not joined[10:20].any()
    assert joined.dtype == np.float32


def testJoinNothingGivesAnEmptyClip() -> None:
    assert len(joinWithPauses([], 24000, 0.25)) == 0


def testSilenceDetection(toneClip) -> None:
    assert isSilent(np.zeros(100, dtype=np.float32))
    assert not isSilent(toneClip(0.5).samples)


def testFormatDuration() -> None:
    assert formatDuration(0) == "0:00"
    assert formatDuration(75.4) == "1:15"


def testReferenceAdviceNudgesTowardTheRightLength() -> None:
    assert "short" in referenceAdvice(3.0, "Clip")
    assert "first 30" in referenceAdvice(45.0, "Clip")
    assert "Generate tab" in referenceAdvice(12.0, "Clip")


def testUnknownExtensionExportsWav(tmp_path, toneClip) -> None:
    path = exportAudio(toneClip(0.5), tmp_path / "speech.xyz")

    assert path.suffix == ".wav"
    assert path.is_file()


def testMp3ExportWithoutFfmpegIsExplained(tmp_path, toneClip, monkeypatch) -> None:
    monkeypatch.setattr(audioFileService, "findFfmpeg", lambda: None)

    with pytest.raises(AudioFileError, match="ffmpeg"):
        exportAudio(toneClip(0.5), tmp_path / "speech.mp3")


@pytest.mark.skipif(findFfmpeg() is None, reason="ffmpeg is not installed")
def testMp3ExportAndM4aDecodeWithFfmpeg(tmp_path, toneClip) -> None:
    mp3Path = exportAudio(toneClip(1.0), tmp_path / "speech.mp3")
    assert loadAudio(mp3Path).durationSeconds == pytest.approx(1.0, abs=0.1)

    clip = audioFileService.decodeWithFfmpeg(mp3Path)
    assert isinstance(clip, AudioClip)
    assert clip.sampleRate == audioFileService.decodeSampleRate
    assert not isSilent(clip.samples)
