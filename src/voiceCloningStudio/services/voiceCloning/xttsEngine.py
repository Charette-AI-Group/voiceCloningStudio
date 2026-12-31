"""Coqui XTTS v2: load once, then speak one chunk at a time in a cloned voice.

torch and TTS are imported on first use, inside the worker thread: together
they take several seconds to import, which would otherwise freeze start-up.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

import numpy as np

from voiceCloningStudio import appConfig
from voiceCloningStudio.models.voiceModels import DeviceInfo
from voiceCloningStudio.services.voiceCloning import audioFileService

logger = logging.getLogger(__name__)

defaultSampleRate = 24000


def isModelDownloaded(
    repoId: str = appConfig.xttsRepoId, cacheDir: Path | None = None
) -> bool:
    """Whether the model is already in the Hugging Face cache, where coqui-tts fetches it.

    Only decides which status message to show, so any doubt answers no.
    """
    try:
        from huggingface_hub import try_to_load_from_cache
    except ImportError:
        return False
    found = try_to_load_from_cache(
        repoId, "model.pth", cache_dir=str(cacheDir) if cacheDir else None
    )
    return isinstance(found, str) and Path(found).is_file()


def loadReferenceAudio(audioPath: str, samplingRate: int) -> Any:
    """Stand-in for XTTS's own reference loader, as a (1, samples) tensor.

    From torch 2.9, torchaudio.load decodes through torchcodec, which needs the
    FFmpeg shared DLLs; a usual (static) ffmpeg.exe does not provide them, so
    the stock loader fails on Windows. This one reads the file with soundfile
    (or ffmpeg.exe for M4A and the like) and resamples with torchaudio, which
    needs no FFmpeg at all.
    """
    import torch
    import torchaudio

    clip = audioFileService.loadAudio(Path(audioPath))
    audio = torch.from_numpy(clip.samples).unsqueeze(0)
    if clip.sampleRate != samplingRate:
        audio = torchaudio.functional.resample(audio, clip.sampleRate, samplingRate)
    return audio.clip_(-1, 1)


class XttsEngine:
    def __init__(self, modelName: str = appConfig.xttsModelName) -> None:
        self.modelName = modelName
        self.model: Any = None
        self.deviceKind = ""
        self.voiceKey: tuple[str, int, int] | None = None
        self.voiceLatents: tuple[Any, Any] | None = None

    @property
    def isLoaded(self) -> bool:
        return self.model is not None

    @property
    def sampleRate(self) -> int:
        if self.model is None:
            return defaultSampleRate
        return int(self.model.config.audio.output_sample_rate)

    def load(self, device: DeviceInfo) -> None:
        """Download on first use (about 2 GB), then load onto the device."""
        # Without this, coqui-tts asks on the console to accept the model
        # licence, and a windowed app has no console to answer from. The user
        # accepts it in the app instead, with the consent checkbox.
        os.environ["COQUI_TOS_AGREED"] = "1"
        from TTS.api import TTS
        from TTS.tts.models import xtts

        xtts.load_audio = loadReferenceAudio

        api = TTS(self.modelName, progress_bar=False)
        api.to(device.torchDevice)
        self.model = api.synthesizer.tts_model
        self.deviceKind = device.torchDevice
        self.voiceKey = None
        self.voiceLatents = None
        logger.info("Loaded %s on %s", self.modelName, device.torchDevice)

    def unload(self) -> None:
        """Free the graphics card for another model; the next load reads it from disk."""
        self.model = None
        self.voiceKey = None
        self.voiceLatents = None
        try:
            import torch

            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        except ImportError:
            pass

    def prepareVoice(self, referencePath: Path) -> None:
        """Analyse the reference clip once; reused until the file changes."""
        if self.model is None:
            raise RuntimeError("Load the voice model before preparing a voice.")
        stat = referencePath.stat()
        key = (str(referencePath.resolve()), stat.st_mtime_ns, stat.st_size)
        if key == self.voiceKey:
            return
        import torch

        with torch.inference_mode():
            gptLatent, speakerEmbedding = self.model.get_conditioning_latents(
                audio_path=[str(referencePath)]
            )
        self.voiceLatents = (gptLatent, speakerEmbedding)
        self.voiceKey = key

    def speak(self, text: str, language: str, speed: float) -> np.ndarray:
        if self.model is None or self.voiceLatents is None:
            raise RuntimeError("Load the model and prepare a voice before speaking.")
        import torch

        gptLatent, speakerEmbedding = self.voiceLatents
        with torch.inference_mode():
            output = self.model.inference(
                text, language, gptLatent, speakerEmbedding,
                speed=speed, enable_text_splitting=False,
            )
        wav = output["wav"]
        if hasattr(wav, "detach"):
            wav = wav.detach().cpu().numpy()
        return np.asarray(wav, dtype=np.float32).reshape(-1)
