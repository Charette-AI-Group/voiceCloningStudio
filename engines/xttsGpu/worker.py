"""Coqui XTTS v2 running in its own CUDA 12.4 environment behind workerProtocol.

Used when the app's own PyTorch is CPU-only (the standalone Windows release)
and the user installed GPU support from the Voice tab's Device picker.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))
from workerProtocol import EngineBase, main  # noqa: E402


def loadReferenceAudio(audioPath: str, samplingRate: int):
    """Read WAV/FLAC/OGG with soundfile and resample with torchaudio."""
    import soundfile as sf
    import torch
    import torchaudio

    samples, rate = sf.read(audioPath, dtype="float32", always_2d=False)
    if samples.ndim > 1:
        samples = samples.mean(axis=1)
    audio = torch.from_numpy(np.ascontiguousarray(samples, dtype=np.float32)).unsqueeze(0)
    if rate != samplingRate:
        audio = torchaudio.functional.resample(audio, rate, samplingRate)
    return audio.clip_(-1, 1)


class XttsGpuEngine(EngineBase):
    def __init__(self, channel) -> None:
        self.channel = channel
        self.model = None
        self.device = "cpu"
        self.referenceKey: tuple[str, int, int] | None = None
        self.voiceLatents = None

    def load(self, device: str) -> None:
        os.environ["COQUI_TOS_AGREED"] = "1"
        from TTS.api import TTS
        from TTS.tts.models import xtts

        xtts.load_audio = loadReferenceAudio
        self.channel.status("Loading XTTS v2 on the GPU...")
        api = TTS("tts_models/multilingual/multi-dataset/xtts_v2", progress_bar=False)
        api.to(device)
        self.model = api.synthesizer.tts_model
        self.device = device
        self.sampleRate = int(self.model.config.audio.output_sample_rate)
        self.referenceKey = None
        self.voiceLatents = None

    def prepare(self, referencePath: str) -> None:
        import torch

        path = Path(referencePath)
        stat = path.stat()
        key = (str(path.resolve()), stat.st_mtime_ns, stat.st_size)
        if key == self.referenceKey:
            return
        with torch.inference_mode():
            self.voiceLatents = self.model.get_conditioning_latents(audio_path=[str(path)])
        self.referenceKey = key

    def speak(self, text: str, language: str, speed: float) -> np.ndarray:
        import torch

        gptLatent, speakerEmbedding = self.voiceLatents
        with torch.inference_mode():
            result = self.model.inference(
                text=text,
                language=language,
                gpt_cond_latent=gptLatent,
                speaker_embedding=speakerEmbedding,
                speed=speed,
            )
        wav = result["wav"]
        if hasattr(wav, "detach"):
            wav = wav.detach().cpu().numpy()
        return np.asarray(wav, dtype=np.float32).reshape(-1)


if __name__ == "__main__":
    raise SystemExit(main(XttsGpuEngine))
