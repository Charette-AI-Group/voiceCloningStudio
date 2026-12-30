"""Listening to a saved voice without making it the current reference clip."""

from __future__ import annotations

from pathlib import Path

from voiceCloningStudio.models.voiceModels import AudioClip, VoiceProfile
from voiceCloningStudio.services.languageService import tr
from voiceCloningStudio.services.voiceCloning import audioFileService, voiceFolderService
from voiceCloningStudio.services.voiceCloning.playbackService import (
    PlaybackError,
    PlaybackService,
)


def loadPreview(profile: VoiceProfile, since: int | None = None) -> AudioClip:
    """Read the saved recording; runs in a background task."""
    if since is None:
        since = voiceFolderService.mark()

    def current() -> Path:
        change = voiceFolderService.followProfile(profile.profileId, since)
        return profile.audioPath if change is None else change.newPath

    try:
        return audioFileService.loadAudio(current())
    except audioFileService.AudioFileError:
        latest = current()
        if latest.is_file():
            return audioFileService.loadAudio(latest)
        raise


class SavedVoicePreviewService:
    """Own player, so stopping a preview never stops another section's sound."""

    def __init__(self, playback: PlaybackService | None = None) -> None:
        self.playback = playback or PlaybackService()

    @property
    def isPlaying(self) -> bool:
        return self.playback.isPlaying

    def play(self, clip: AudioClip) -> None:
        if clip.durationSeconds <= 0:
            raise PlaybackError(tr("playbackFailed", detail=tr("savedVoiceEmpty")))
        self.playback.play(clip)

    def stop(self) -> None:
        self.playback.stopOwn()
