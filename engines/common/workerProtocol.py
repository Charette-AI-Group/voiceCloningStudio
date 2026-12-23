"""The line protocol between Voice Cloning Studio and an engine worker process.

Each extra voice model runs in its own virtual environment, so its packages
(torch, transformers, numpy...) never clash with the app's. The app starts
engines/<name>/worker.py with that environment's Python and talks to it:

  app -> worker, one JSON object per line on stdin:
    {"id": 1, "command": "load", "device": "cuda"}
    {"id": 2, "command": "prepare", "reference": "C:/.../reference.wav"}
    {"id": 3, "command": "speak", "text": "...", "language": "fr", "speed": 1.0,
     "output": "C:/.../piece.wav"}
    {"id": 4, "command": "quit"}

  worker -> app, one JSON object per line on stdout:
    {"event": "ready"}                       once, when it can take commands
    {"event": "status", "message": "..."}    progress worth showing
    {"id": 1, "ok": true, "sampleRate": 24000}
    {"id": 3, "ok": false, "error": "short text", "detail": "traceback"}

Libraries print freely, so the worker keeps the real stdout for the protocol
and sends everything else printed to stderr, which the app logs.
This file runs inside each engine's environment: standard library, numpy and
soundfile only.
"""

from __future__ import annotations

import json
import os
import sys
import traceback
from typing import Any, TextIO

import numpy as np

# The app sets the Models folder in Documents (HF_HUB_CACHE). huggingface_hub 0.36
# has no HF_HUB_DISABLE_SYMLINKS setting, so tell it directly to use copies:
# without Developer Mode, its symlinks fail with WinError 1314.
os.environ["HF_HUB_DISABLE_SYMLINKS"] = "1"
try:
    from huggingface_hub import constants as _hubConstants
    from huggingface_hub import file_download as _hubFileDownload

    if not hasattr(_hubConstants, "HF_HUB_DISABLE_SYMLINKS"):
        _hubFileDownload.are_symlinks_supported = lambda cache_dir=None: False
except ImportError:
    pass


class EngineBase:
    """What each worker implements; one sentence per speak call."""

    sampleRate = 24000

    def load(self, device: str) -> None:
        raise NotImplementedError

    def prepare(self, referencePath: str) -> None:
        raise NotImplementedError

    def speak(self, text: str, language: str, speed: float) -> np.ndarray:
        raise NotImplementedError


class Channel:
    def __init__(self, stream: TextIO) -> None:
        self.stream = stream

    def send(self, message: dict[str, Any]) -> None:
        self.stream.write(json.dumps(message) + "\n")
        self.stream.flush()

    def status(self, message: str) -> None:
        self.send({"event": "status", "message": message})


def takeStdout() -> Channel:
    """Keep the real stdout for replies; anything printed goes to stderr."""
    protocolFd = os.dup(1)
    os.dup2(2, 1)
    sys.stdout = sys.stderr
    return Channel(os.fdopen(protocolFd, "w", encoding="utf-8", buffering=1))


def writeWav(path: str, samples: np.ndarray, sampleRate: int) -> None:
    import soundfile

    mono = np.asarray(samples, dtype=np.float32).reshape(-1)
    soundfile.write(path, mono, sampleRate, subtype="FLOAT")


def handle(engine: EngineBase, request: dict[str, Any]) -> dict[str, Any]:
    command = request.get("command")
    if command == "load":
        engine.load(str(request.get("device", "cpu")))
        return {"sampleRate": engine.sampleRate}
    if command == "prepare":
        engine.prepare(str(request["reference"]))
        return {}
    if command == "speak":
        samples = engine.speak(
            str(request["text"]), str(request["language"]), float(request.get("speed", 1.0))
        )
        writeWav(str(request["output"]), samples, engine.sampleRate)
        return {"output": request["output"], "sampleRate": engine.sampleRate}
    raise ValueError(f"Unknown command: {command!r}")


def main(makeEngine: Any, prefetch: Any) -> None:
    """--prefetch downloads the model files (setup's last step); otherwise serve."""
    if "--prefetch" in sys.argv:
        prefetchWithRetries(prefetch)
    else:
        serve(makeEngine)


def prefetchWithRetries(prefetch: Any, attempts: int = 30) -> None:
    """Hugging Face downloads resume where they stopped, so retrying is cheap."""
    import time

    for attempt in range(1, attempts + 1):
        try:
            prefetch()
            print("Model files are ready.", flush=True)
            return
        except Exception as error:  # Network drops surface as many types.
            print(f"Download interrupted ({error}); retry {attempt} of {attempts}.", flush=True)
            time.sleep(min(120, 10 * attempt))
    raise SystemExit(1)


def serve(makeEngine: Any) -> None:
    """Answer requests until "quit" or the app closes stdin."""
    channel = takeStdout()
    sys.stdin.reconfigure(encoding="utf-8")
    engine = makeEngine(channel)
    channel.send({"event": "ready"})
    for line in sys.stdin:
        if not line.strip():
            continue
        request = json.loads(line)
        if request.get("command") == "quit":
            channel.send({"id": request.get("id"), "ok": True})
            break
        try:
            reply = {"id": request.get("id"), "ok": True, **handle(engine, request)}
        except Exception as error:  # Every failure goes back to the app, explained.
            traceback.print_exc()
            reply = {
                "id": request.get("id"),
                "ok": False,
                "error": str(error) or type(error).__name__,
                "detail": traceback.format_exc(),
            }
        channel.send(reply)
