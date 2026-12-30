"""Playing clips through the default speakers without waiting for them to end."""

from __future__ import annotations

import logging
import time
from typing import Any

from voiceCloningStudio.models.voiceModels import AudioClip
from voiceCloningStudio.services.languageService import tr

logger = logging.getLogger(__name__)


class PlaybackError(Exception):
    """The audio could not be played."""


class PlaybackTracker:
    """sounddevice plays one clip at a time; this says which play is the current one."""

    counter = 0
    current = 0


tracker = PlaybackTracker()


class PlaybackService:
    def __init__(self, backend: Any = None) -> None:
        # sounddevice, imported on first use; tests pass a stand-in.
        self.backend = backend
        self.token = 0
        self.stream: Any = None
        self.endsAt = 0.0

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
            tracker.current = 0
            backend.play(clip.samples, clip.sampleRate)
        except Exception as error:  # PortAudio raises its own types.
            raise PlaybackError(tr("playbackFailed", detail=error)) from error
        tracker.counter += 1
        self.token = tracker.counter
        tracker.current = self.token
        self.endsAt = time.monotonic() + clip.durationSeconds
        getStream = getattr(backend, "get_stream", None)
        self.stream = None
        if getStream is not None:
            try:
                self.stream = getStream()
            except Exception:
                logger.debug("Could not read the playback stream", exc_info=True)

    @property
    def ownsPlayback(self) -> bool:
        """Whether the latest sound to start here has not been replaced or stopped."""
        return self.token != 0 and self.token == tracker.current

    @property
    def isPlaying(self) -> bool:
        if not self.ownsPlayback:
            return False
        if self.stream is None:
            return time.monotonic() < self.endsAt
        # Rescanning microphones forgets the stream and restarts the audio system.
        if hasattr(self.backend, "_last_callback") and self.backend._last_callback is None:
            return False
        try:
            return bool(self.stream.active)
        except Exception:
            logger.debug("Could not read the playback state", exc_info=True)
            return False

    def stopOwn(self) -> None:
        """Stop only if this player started what is playing now."""
        if self.ownsPlayback:
            self.stop()

    def stop(self) -> None:
        if self.backend is None:
            return
        tracker.current = 0
        try:
            self.backend.stop()
        except Exception:
            logger.exception("Stopping playback failed")
