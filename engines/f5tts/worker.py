"""F5-TTS behind the worker protocol: the official English model, a French fine-tune,
and a Quebec French fine-tune of that French model.

All three checkpoints are CC BY-NC 4.0 (non-commercial). F5-TTS needs the words of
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
# A community fine-tune of the French model on Quebec French voices (CC BY-NC 4.0).
quebecRepo = "tontate/f5-tts-quebec-french-finetune"
quebecCheckpoint = "model_quebec_v1.safetensors"
# The language code the app sends for Quebec French.
quebecFrench = "fr-ca"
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
        key = "qc" if language == quebecFrench else "fr" if language == "fr" else "en"
        if key not in self.models:
            from f5_tts.api import F5TTS

            if key in ("fr", "qc"):
                self.models[key] = self.loadFrenchModel(quebec=key == "qc")
            else:
                self.channel.status("Loading the English F5-TTS model...")
                self.models[key] = F5TTS(model="F5TTS_v1_Base", device=self.device)
        return self.models[key]

    def loadFrenchModel(self, quebec: bool):
        from f5_tts.api import F5TTS
        from huggingface_hub import hf_hub_download

        try:
            if quebec:
                self.channel.status("Loading the Quebec French F5-TTS model...")
                checkpoint = hf_hub_download(quebecRepo, quebecCheckpoint)
                vocab = hf_hub_download(quebecRepo, "vocab.txt")
            else:
                self.channel.status("Loading the French F5-TTS model...")
                checkpoint = hf_hub_download(frenchRepo, "model_last_reduced.pt")
                vocab = hf_hub_download(frenchRepo, "vocab.txt")
        except Exception:  # noqa: BLE001 - offline, missing file, or unreadable
            if not quebec:
                raise
            # Not downloaded yet: speak French rather than fail.
            self.channel.status(
                "The Quebec French model is not installed; using the French model."
            )
            return self.modelFor("fr")
        return F5TTS(
            model="F5TTS_Base", ckpt_file=checkpoint, vocab_file=vocab, device=self.device
        )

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
    hf_hub_download(quebecRepo, quebecCheckpoint)
    hf_hub_download(quebecRepo, "vocab.txt")
    snapshot_download(whisperRepo, allow_patterns=["*.json", "*.txt", "model.safetensors"])


if __name__ == "__main__":
    main(F5Engine, prefetch)
