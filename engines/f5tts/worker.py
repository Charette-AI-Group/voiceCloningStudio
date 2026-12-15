"""F5-TTS behind the worker protocol: the official English model, and a French fine-tune.

Both checkpoints are CC BY-NC 4.0 (non-commercial). F5-TTS needs the words of
the reference clip; it transcribes them itself with Whisper the first time a
clip is used.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))
from workerProtocol import EngineBase, main  # noqa: E402

frenchRepo = "RASPIAUDIO/F5-French-MixedSpeakers-reduced"
# What F5-TTS uses to transcribe the reference clip.
whisperRepo = "openai/whisper-large-v3-turbo"


class F5Engine(EngineBase):
    def __init__(self, channel) -> None:
        self.channel = channel
        self.device = "cpu"
        self.models: dict[str, object] = {}
        self.referencePath = ""
        self.referenceText = ""

    def load(self, device: str) -> None:
        self.device = device
        self.sampleRate = 24000

    def modelFor(self, language: str):
        key = "fr" if language == "fr" else "en"
        if key not in self.models:
            from f5_tts.api import F5TTS

            if key == "fr":
                from huggingface_hub import hf_hub_download

                self.channel.status("Loading the French F5-TTS model...")
                checkpoint = hf_hub_download(frenchRepo, "model_last_reduced.pt")
                vocab = hf_hub_download(frenchRepo, "vocab.txt")
                self.models[key] = F5TTS(
                    model="F5TTS_Base", ckpt_file=checkpoint, vocab_file=vocab, device=self.device
                )
            else:
                self.channel.status("Loading the English F5-TTS model...")
                self.models[key] = F5TTS(model="F5TTS_v1_Base", device=self.device)
        return self.models[key]

    def prepare(self, referencePath: str) -> None:
        if referencePath == self.referencePath:
            return
        from f5_tts.infer.utils_infer import preprocess_ref_audio_text

        self.channel.status("Transcribing the reference clip...")
        # Clips the reference to about 12 seconds and transcribes it with Whisper.
        self.clippedPath, self.referenceText = preprocess_ref_audio_text(referencePath, "")
        self.referencePath = referencePath

    def speak(self, text: str, language: str, speed: float) -> np.ndarray:
        model = self.modelFor(language)
        wav, sampleRate, _ = model.infer(
            ref_file=self.clippedPath,
            ref_text=self.referenceText,
            gen_text=text,
            speed=speed,
            remove_silence=False,
            show_info=lambda *args: None,
        )
        self.sampleRate = int(sampleRate)
        return np.asarray(wav, dtype=np.float32).reshape(-1)


def prefetch() -> None:
    from huggingface_hub import hf_hub_download, snapshot_download

    hf_hub_download("SWivid/F5-TTS", "F5TTS_v1_Base/model_1250000.safetensors")
    snapshot_download("charactr/vocos-mel-24khz")
    hf_hub_download(frenchRepo, "model_last_reduced.pt")
    hf_hub_download(frenchRepo, "vocab.txt")
    snapshot_download(whisperRepo, allow_patterns=["*.json", "*.txt", "model.safetensors"])


if __name__ == "__main__":
    main(F5Engine, prefetch)
