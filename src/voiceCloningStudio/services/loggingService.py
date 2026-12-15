"""Where log messages go, and a safe place for library output under pythonw."""

from __future__ import annotations

import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from voiceCloningStudio import appConfig


def configureLogging(logFile: Path | None = None) -> Path:
    """Log to a small rotating file in the app data folder; returns its path.

    pythonw (used by runApp.cmd) starts with sys.stdout and sys.stderr set to
    None, and libraries that print progress - tqdm, coqui-tts - crash on their
    first write. They get the null device instead.
    """
    for streamName in ("stdout", "stderr"):
        if getattr(sys, streamName) is None:
            setattr(sys, streamName, open(os.devnull, "w", encoding="utf-8"))  # noqa: SIM115
    path = logFile or appConfig.logFile
    path.parent.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(path, maxBytes=1_000_000, backupCount=2, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addHandler(handler)
    return path
