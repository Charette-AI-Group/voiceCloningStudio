"""OpenVoice V2 worker: MeloTTS speaks the text, the tone color converter gives it the voice.

Runs in engines/openvoice/.venv (Python 3.12); see engines/common/workerProtocol.py.
"""

from __future__ import annotations

import sys
import tempfile
import types
from pathlib import Path

import numpy as np

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "common"))
from workerProtocol import EngineBase, main  # noqa: E402

converterRepo = "myshell-ai/OpenVoiceV2"
# Language: (MeloTTS language, its speaker, that speaker's tone file, MeloTTS repo).
meloVoices = {
    "en": (
        "EN_NEWEST", "EN-Newest", "base_speakers/ses/en-newest.pth",
        "myshell-ai/MeloTTS-English-v3",
    ),
    "fr": ("FR", "FR", "base_speakers/ses/fr.pth", "myshell-ai/MeloTTS-French"),
}
bertRepos = ("bert-base-uncased", "dbmdz/bert-base-french-europeana-cased")
nltkPackages = ("averaged_perceptron_tagger_eng", "averaged_perceptron_tagger", "cmudict")
# MeloTTS imports every language at start; only English and French are used, and
# the others need large dictionaries (MeCab, Korean) the app never installs.
unusedMeloModules = (
    "japanese", "japanese_bert", "korean", "chinese", "chinese_mix", "chinese_bert",
    "spanish", "spanish_bert",
)


def distributePhone(phoneCount: int, wordCount: int) -> list[int]:
    """MeloTTS's japanese.distribute_phone: spread phones evenly over the words."""
    perWord = [0] * wordCount
    for _ in range(phoneCount):
        perWord[perWord.index(min(perWord))] += 1
    return perWord


def stubUnusedLanguages() -> None:
    def unavailable(*_args, **_kwargs):
        raise RuntimeError("Only English and French are installed.")

    for name in unusedMeloModules:
        module = types.ModuleType(f"melo.text.{name}")
        module.text_normalize = unavailable
        module.g2p = unavailable
        module.get_bert_feature = unavailable
        module.distribute_phone = distributePhone  # English borrows it from japanese.
        sys.modules[f"melo.text.{name}"] = module


def makeConverter(config: str, device: str):
    """The tone color converter without its watermark.

    ToneColorConverter passes enable_watermark on to a base class that rejects
    it, and the watermark needs the wavmark package, which is not installed.
    """
    from openvoice.api import OpenVoiceBaseClass, ToneColorConverter

    converter = ToneColorConverter.__new__(ToneColorConverter)
    OpenVoiceBaseClass.__init__(converter, config, device=device)
    converter.watermark_model = None
    converter.version = getattr(converter.hps, "_version_", "v1")
    return converter


class OpenVoiceEngine(EngineBase):
    def __init__(self, channel) -> None:
        self.channel = channel
        self.converter = None
        self.speakers: dict[str, object] = {}
        self.sourceVoices: dict[str, object] = {}
        self.target = None
        self.referencePath = ""
        self.device = "cpu"
        self.scratch = Path(tempfile.mkdtemp(prefix="openvoice-"))

    def load(self, device: str) -> None:
        from huggingface_hub import hf_hub_download

        self.channel.status("Loading OpenVoice V2...")
        self.device = device
        config = hf_hub_download(converterRepo, "converter/config.json")
        checkpoint = hf_hub_download(converterRepo, "converter/checkpoint.pth")
        self.converter = makeConverter(config, device)
        self.converter.load_ckpt(checkpoint)
        self.sampleRate = int(self.converter.hps.data.sampling_rate)

    def prepare(self, referencePath: str) -> None:
        if referencePath == self.referencePath:
            return
        self.target = self.converter.extract_se([referencePath])
        self.referencePath = referencePath

    def speakerFor(self, language: str):
        if language not in self.speakers:
            import torch
            from huggingface_hub import hf_hub_download

            stubUnusedLanguages()
            from melo.api import TTS

            meloLanguage, _speaker, sourceFile, _repo = meloVoices[language]
            self.channel.status(f"Loading the MeloTTS {language.upper()} voice...")
            self.speakers[language] = TTS(language=meloLanguage, device=self.device)
            path = hf_hub_download(converterRepo, sourceFile)
            self.sourceVoices[language] = torch.load(path, map_location=self.device)
        return self.speakers[language]

    def speak(self, text: str, language: str, speed: float) -> np.ndarray:
        language = language if language in meloVoices else "en"
        tts = self.speakerFor(language)
        speakerId = tts.hps.data.spk2id[meloVoices[language][1]]
        basePath = self.scratch / "base.wav"
        tts.tts_to_file(text, speakerId, str(basePath), speed=speed, quiet=True)
        audio = self.converter.convert(
            audio_src_path=str(basePath),
            src_se=self.sourceVoices[language],
            tgt_se=self.target,
            output_path=None,
        )
        return np.asarray(audio, dtype=np.float32).reshape(-1)


def prefetch() -> None:
    import nltk
    from huggingface_hub import snapshot_download

    snapshot_download(converterRepo)
    for _language, (_melo, _speaker, _source, repo) in meloVoices.items():
        snapshot_download(repo)
    for repo in bertRepos:
        snapshot_download(repo, allow_patterns=["*.json", "*.txt", "pytorch_model.bin"])
    for package in nltkPackages:
        if not nltk.download(package, quiet=True, raise_on_error=True):
            raise OSError(f"Could not download the NLTK package {package}.")


if __name__ == "__main__":
    main(OpenVoiceEngine, prefetch)
