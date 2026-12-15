"""Playing clips through the default speakers without waiting for them to end."""

from __future__ import annotations

import logging
from typing import Any

from voiceCloningStudio.models.voiceModels import AudioClip

logger = logging.getLogger(__name__)


class PlaybackError(Exception):
    """The audio could not be played."""


class PlaybackService:
    def __init__(self, backend: Any = None) -> None:
        # sounddevice, imported on first use; tests pass a stand-in.
        self.backend = backend

    def soundBackend(self) -> Any:
        if self.backend is None:
            import sounddevice

            self.backend = sounddevice
        return self.backend

    def play(self, clip: AudioClip) -> None:
        if clip.durationSeconds <= 0:
            return
        try:
            backend = self.soundBackend()
            backend.stop()
            backend.play(clip.samples, clip.sampleRate)
        except Exception as error:  # PortAudio raises its own types.
            raise PlaybackError(
                f"Could not play the audio.\n\n{error}\n\n"
                "Check that speakers or headphones are connected."
            ) from error

    def stop(self) -> None:
        if self.backend is None:
            return
        try:
            self.backend.stop()
        except Exception:
            logger.exception("Stopping playback failed")
