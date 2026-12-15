"""Reading, writing, and combining audio files.

WAV, FLAC, OGG and (with a recent libsndfile) MP3 are read directly; anything
else, such as M4A, is decoded with ffmpeg when it is installed.
"""

from __future__ import annotations

import logging
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile

from voiceCloningStudio import appConfig
from voiceCloningStudio.models.voiceModels import AudioClip

logger = logging.getLogger(__name__)

decodeSampleRate = 24000
# A console window flashing up for every ffmpeg call looks like a crash.
noWindowFlags = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class AudioFileError(Exception):
    """A file that could not be read or written, said in plain words."""


def findFfmpeg() -> str | None:
    return shutil.which("ffmpeg")


def loadAudio(path: Path) -> AudioClip:
    if not path.is_file():
        raise AudioFileError(f"The file does not exist:\n{path}")
    try:
        samples, sampleRate = soundfile.read(str(path), dtype="float32", always_2d=True)
    except (RuntimeError, OSError, ValueError, TypeError) as error:
        logger.info("soundfile could not read %s (%s); trying ffmpeg", path, error)
        return decodeWithFfmpeg(path)
    return AudioClip(toMono(samples), int(sampleRate))


def decodeWithFfmpeg(path: Path) -> AudioClip:
    ffmpeg = findFfmpeg()
    if ffmpeg is None:
        raise AudioFileError(
            f"Could not read {path.name}.\n\nThis format needs ffmpeg, which was not found. "
            "Install ffmpeg and make sure it is on your PATH, or convert the file to WAV."
        )
    command = [ffmpeg, "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1",
               "-ar", str(decodeSampleRate), "pipe:1"]
    result = subprocess.run(command, capture_output=True, creationflags=noWindowFlags, check=False)
    if result.returncode != 0 or not result.stdout:
        detail = result.stderr.decode(errors="replace").strip() or "no audio found"
        raise AudioFileError(f"Could not read {path.name}.\n\nffmpeg said: {detail}")
    samples = np.frombuffer(result.stdout, dtype=np.float32).copy()
    return AudioClip(samples, decodeSampleRate)


def toMono(samples: np.ndarray) -> np.ndarray:
    array = np.asarray(samples, dtype=np.float32)
    if array.ndim == 2:
        array = array.mean(axis=1)
    return np.ascontiguousarray(array, dtype=np.float32)


def saveWav(clip: AudioClip, path: Path) -> Path:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        samples = np.clip(clip.samples, -1.0, 1.0)
        soundfile.write(str(path), samples, clip.sampleRate, subtype="PCM_16")
    except (RuntimeError, OSError, ValueError) as error:
        raise AudioFileError(f"Could not save the audio to:\n{path}\n\n{error}") from error
    return path


def exportMp3(clip: AudioClip, path: Path) -> Path:
    ffmpeg = findFfmpeg()
    if ffmpeg is None:
        raise AudioFileError(
            "MP3 export needs ffmpeg, which was not found.\n\n"
            "Install ffmpeg and put it on your PATH, or export as WAV instead."
        )
    with tempfile.TemporaryDirectory() as folder:
        wavPath = saveWav(clip, Path(folder) / "export.wav")
        command = [ffmpeg, "-y", "-v", "error", "-i", str(wavPath), "-codec:a", "libmp3lame",
                   "-q:a", "2", str(path)]
        result = subprocess.run(
            command, capture_output=True, creationflags=noWindowFlags, check=False
        )
    if result.returncode != 0:
        detail = result.stderr.decode(errors="replace").strip()
        raise AudioFileError(f"Could not export the MP3 to:\n{path}\n\nffmpeg said: {detail}")
    return path


def exportAudio(clip: AudioClip, path: Path) -> Path:
    """WAV or MP3, chosen by the file extension; anything else becomes WAV."""
    if path.suffix.lower() == ".mp3":
        return exportMp3(clip, path)
    if path.suffix.lower() != ".wav":
        path = path.with_suffix(".wav")
    return saveWav(clip, path)


def joinWithPauses(pieces: list[np.ndarray], sampleRate: int, pauseSeconds: float) -> np.ndarray:
    if not pieces:
        return np.zeros(0, dtype=np.float32)
    pause = np.zeros(int(round(sampleRate * pauseSeconds)), dtype=np.float32)
    joined: list[np.ndarray] = []
    for index, piece in enumerate(pieces):
        if index:
            joined.append(pause)
        joined.append(np.asarray(piece, dtype=np.float32).reshape(-1))
    return np.concatenate(joined)


def peakLevel(samples: np.ndarray) -> float:
    return float(np.max(np.abs(samples))) if len(samples) else 0.0


def rmsLevel(samples: np.ndarray) -> float:
    if not len(samples):
        return 0.0
    return float(np.sqrt(np.mean(np.square(samples, dtype=np.float64))))


def isSilent(samples: np.ndarray, threshold: float = 1e-3) -> bool:
    return rmsLevel(samples) < threshold


def formatDuration(seconds: float) -> str:
    minutes, wholeSeconds = divmod(int(round(seconds)), 60)
    return f"{minutes}:{wholeSeconds:02d}"


def referenceAdvice(seconds: float, label: str) -> str:
    """What the status bar says once a reference clip is ready."""
    length = formatDuration(seconds)
    shortest = appConfig.minReferenceSeconds
    longest = appConfig.maxReferenceSeconds
    if seconds < shortest:
        return (f"{label} is ready ({length}), but it is short; "
                f"{shortest:g} to {longest:g} seconds of speech clones better.")
    if seconds > longest:
        return f"{label} is ready ({length}); only about the first {longest:g} seconds are used."
    return f"{label} is ready ({length}). Write your script on the Generate tab."
