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

# Zyphra's code is unpacked by setup rather than installed: its package list
# leaves out zonos.backbone, so an installed copy cannot load the model.
for source in sorted((here / "source").glob("Zonos-*")):
    sys.path.insert(0, str(source))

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
        self.useFastestPrecision()
        self.sampleRate = int(self.model.autoencoder.sampling_rate)

    def useFastestPrecision(self) -> None:
        """Zonos runs in bfloat16, which cards before the RTX 30 series only emulate.

        On those (the TITAN RTX among them) float32 is several times faster and
        fits easily, so the model and its generation cache switch to it.
        """
        import functools

        import torch

        if not self.device.startswith("cuda") or torch.cuda.get_device_capability(
            torch.device(self.device)
        )[0] >= 8:
            self.dtype = torch.bfloat16
            return
        self.dtype = torch.float32
        self.model.to(dtype=self.dtype)
        self.model.setup_cache = functools.partial(self.model.setup_cache, dtype=self.dtype)
        if os.environ.get("ZONOS_CUDA_GRAPHS") == "1":
            self.model.can_use_cudagraphs = lambda: True

    def prepare(self, referencePath: str) -> None:
        if referencePath == self.referencePath:
            return
        import soundfile
        import torch

        samples, rate = soundfile.read(referencePath, dtype="float32", always_2d=True)
        if self.model.spk_clone_model is None:
            from zonos.speaker_cloning import SpeakerEmbeddingLDA

            # Built on the processor: on the graphics card, torchaudio 2.6 mixes
            # devices while building its filters. It runs once per voice.
            self.model.spk_clone_model = SpeakerEmbeddingLDA(device="cpu")
        wav = torch.from_numpy(samples.mean(axis=1)).unsqueeze(0)
        speaker = self.model.make_speaker_embedding(wav, rate)
        self.speaker = speaker.to(self.device, dtype=self.dtype)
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
