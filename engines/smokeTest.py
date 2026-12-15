r"""Check an installed voice model end to end: one English and one French sentence.

Run with the app's environment, after the model is installed:
    .venv\Scripts\python.exe engines\smokeTest.py zonos [reference.wav]
Writes engines/logs/<model>-en.wav and -fr.wav and prints the timings and the
graphics card memory the model's worker used.
"""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

import soundfile

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "src"))

from voiceCloningStudio import appConfig  # noqa: E402
from voiceCloningStudio.models.voiceModels import DeviceInfo  # noqa: E402
from voiceCloningStudio.services.voiceCloning.engines.workerClient import (  # noqa: E402
    WorkerEngine,
)

sentences = {
    "en": "Hello, this is a short test of my cloned voice, recorded on my own computer.",
    "fr": "Bonjour, ceci est un court essai de ma voix clonée, enregistrée sur mon ordinateur.",
}


def gpuMemoryMb() -> int:
    """Memory in use on the whole card (Windows does not report it per process)."""
    output = subprocess.run(
        ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
        capture_output=True, text=True, check=False,
    ).stdout
    return int(output.split()[0]) if output.strip() else -1


def main() -> int:
    engineId = sys.argv[1]
    default = appConfig.workingDir / "currentReference.wav"
    reference = Path(sys.argv[2]) if len(sys.argv) > 2 else default
    before = gpuMemoryMb()
    peak = before
    engine = WorkerEngine(engineId)
    engine.statusListener = lambda text: print("  status:", text, flush=True)
    start = time.perf_counter()
    engine.load(DeviceInfo("cuda"))
    print(f"load {time.perf_counter() - start:.1f}s", flush=True)
    start = time.perf_counter()
    engine.prepareVoice(reference)
    print(f"prepare {time.perf_counter() - start:.1f}s", flush=True)
    for language, text in sentences.items():
        for run in (1, 2):
            start = time.perf_counter()
            audio = engine.speak(text, language, 1.0)
            seconds = time.perf_counter() - start
            length = len(audio) / engine.sampleRate
            peak = max(peak, gpuMemoryMb())
            print(f"{language} run {run}: {seconds:.1f}s for {length:.1f}s of audio", flush=True)
        target = appConfig.engineLogsDir / f"{engineId}-{language}.wav"
        soundfile.write(target, audio, engine.sampleRate)
    print(f"gpu memory used by the model: about {peak - before} MB", flush=True)
    engine.unload()
    return 0


if __name__ == "__main__":
    sys.exit(main())
