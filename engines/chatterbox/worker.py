"""Chatterbox Multilingual (Resemble AI, MIT) behind the worker protocol."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))
from workerProtocol import EngineBase, main  # noqa: E402

# Chatterbox's defaults; 0.5 and 0.5 suit most voices.
exaggeration = 0.5
cfgWeight = 0.5


class ChatterboxEngine(EngineBase):
    def __init__(self, channel) -> None:
        self.channel = channel
        self.model = None
        self.referencePath = ""

    def load(self, device: str) -> None:
        import torch
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS

        self.channel.status("Loading Chatterbox Multilingual...")
        self.model = ChatterboxMultilingualTTS.from_pretrained(device=torch.device(device))
        self.sampleRate = int(self.model.sr)

    def prepare(self, referencePath: str) -> None:
        if referencePath != self.referencePath:
            self.model.prepare_conditionals(referencePath, exaggeration=exaggeration)
            self.referencePath = referencePath

    def speak(self, text: str, language: str, speed: float) -> np.ndarray:
        import torch

        with torch.inference_mode():
            wav = self.model.generate(
                text, language_id=language, exaggeration=exaggeration, cfg_weight=cfgWeight
            )
        return wav.detach().cpu().numpy().reshape(-1)


def prefetch() -> None:
    from huggingface_hub import snapshot_download

    from chatterbox import mtl_tts

    snapshot_download(mtl_tts.REPO_ID, allow_patterns=[
        "ve.pt", mtl_tts.DEFAULT_MULTILINGUAL_T3_MODEL, "s3gen.pt",
        "grapheme_mtl_merged_expanded_v1.json", "conds.pt", "Cangjie5_TC.json",
    ])


if __name__ == "__main__":
    main(ChatterboxEngine, prefetch)
