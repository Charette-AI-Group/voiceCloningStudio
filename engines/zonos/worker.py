"""Zonos v0.1 transformer (Zyphra, Apache 2.0) behind the worker protocol.

Zonos turns text into phonemes with eSpeak NG, which setup unpacks next to
this file (espeak/), so nothing is installed system-wide.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "common"))
from workerProtocol import EngineBase, main  # noqa: E402

espeakDir = here / "espeak" / "eSpeak NG"
os.environ.setdefault("PHONEMIZER_ESPEAK_LIBRARY", str(espeakDir / "libespeak-ng.dll"))
os.environ.setdefault("ESPEAK_DATA_PATH", str(espeakDir / "espeak-ng-data"))

modelRepo = "Zyphra/Zonos-v0.1-transformer"
languageCodes = {"en": "en-us", "fr": "fr-fr"}
# Zonos speaks about 15 phonemes a second by default; speed scales that.
naturalSpeakingRate = 15.0


class ZonosEngine(EngineBase):
    def __init__(self, channel) -> None:
        self.channel = channel
        self.model = None
        self.speaker = None
        self.referencePath = ""
        self.device = "cpu"

    def load(self, device: str) -> None:
        from zonos.model import Zonos

        self.channel.status("Loading Zonos...")
        self.device = device
        self.model = Zonos.from_pretrained(modelRepo, device=device)
        self.sampleRate = int(self.model.autoencoder.sampling_rate)

    def prepare(self, referencePath: str) -> None:
        if referencePath == self.referencePath:
            return
        import soundfile
        import torch

        samples, rate = soundfile.read(referencePath, dtype="float32", always_2d=True)
        wav = torch.from_numpy(samples.mean(axis=1)).unsqueeze(0)
        self.speaker = self.model.make_speaker_embedding(wav, rate)
        self.referencePath = referencePath

    def speak(self, text: str, language: str, speed: float) -> np.ndarray:
        import torch
        from zonos.conditioning import make_cond_dict

        condition = make_cond_dict(
            text=text,
            speaker=self.speaker,
            language=languageCodes.get(language, "en-us"),
            speaking_rate=naturalSpeakingRate * speed,
        )
        with torch.inference_mode():
            conditioning = self.model.prepare_conditioning(condition)
            # torch.compile needs Triton, which Windows does not have.
            codes = self.model.generate(
                conditioning, disable_torch_compile=True, progress_bar=False
            )
            wav = self.model.autoencoder.decode(codes)
        return wav[0].float().cpu().numpy().reshape(-1)


def prefetch() -> None:
    from huggingface_hub import snapshot_download

    snapshot_download(modelRepo)
    snapshot_download("Zyphra/Zonos-v0.1-speaker-embedding")


if __name__ == "__main__":
    main(ZonosEngine, prefetch)
