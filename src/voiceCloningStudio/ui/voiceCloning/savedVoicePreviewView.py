"""One Play/Stop button for the voice selected in Saved Voices."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QWidget

from voiceCloningStudio.models.voiceModels import AudioClip, VoiceProfile
from voiceCloningStudio.services.backgroundTask import TaskTracker
from voiceCloningStudio.services.languageService import tr
from voiceCloningStudio.services.voiceCloning.playbackService import (
    PlaybackError,
    PlaybackService,
)
from voiceCloningStudio.services.voiceCloning.savedVoicePreviewService import (
    SavedVoicePreviewService,
    loadPreview,
)
from voiceCloningStudio.ui.widgets.reportingView import ReportingView

pollIntervalMs = 100


class SavedVoicePreviewView(ReportingView):
    """Previews a saved voice; the current reference clip is left alone."""

    previewChanged = Signal(bool)

    def __init__(
        self,
        selectedProfile: Callable[[], VoiceProfile | None],
        playback: PlaybackService | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.selectedProfile = selectedProfile
        self.service = SavedVoicePreviewService(playback)
        self.tasks = TaskTracker(self)
        self.request = 0
        self.isLoading = False
        self.isPlaying = False
        self.isRecording = False
        self.isClosed = False
        self.previewId: str | None = None
        self.pollTimer = QTimer(self)
        self.pollTimer.setInterval(pollIntervalMs)
        self.pollTimer.timeout.connect(self.checkPlayback)

        self.playStopButton = QPushButton()
        self.playStopButton.setObjectName("playStopSavedVoiceButton")
        self.playStopButton.clicked.connect(self.onPlayStopClicked)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.playStopButton)
        self.retranslate()

    @property
    def isActive(self) -> bool:
        return self.isLoading or self.isPlaying

    def retranslate(self) -> None:
        # As wide as the longer label, so the column keeps its width when the label changes.
        button = self.playStopButton
        widths = []
        button.setMinimumWidth(0)
        for key in ("buttonPlay", "buttonStop"):
            button.setText(tr(key))
            widths.append(button.sizeHint().width())
        button.setMinimumWidth(max(widths))
        button.setToolTip(tr("playSavedVoiceTooltip"))
        self.updateButtons()

    def updateButtons(self) -> None:
        self.playStopButton.setText(tr("buttonStop" if self.isActive else "buttonPlay"))
        if self.isActive:
            self.playStopButton.setEnabled(True)
        else:
            self.playStopButton.setEnabled(
                self.selectedProfile() is not None
                and not self.isRecording
                and not self.isClosed
            )

    def onPlayStopClicked(self) -> None:
        if self.isActive:
            self.onStopClicked()
        else:
            self.onPlayClicked()

    def onPlayClicked(self) -> None:
        profile = self.selectedProfile()
        if profile is None:
            self.reportStatus(tr("selectProfileFirst"))
            return
        if self.isRecording or self.isClosed:
            return
        self.stop()
        self.isLoading = True
        self.previewId = profile.profileId
        request = self.request
        self.changed()
        self.reportStatus(tr("statusLoadingSavedVoicePreview", name=profile.name))
        self.tasks.start(
            lambda: loadPreview(profile),
            lambda clip: self.onLoaded(request, profile, clip),
            lambda message: self.onLoadFailed(request, message),
        )

    def onLoaded(self, request: int, profile: VoiceProfile, clip: object) -> None:
        if request != self.request or self.isClosed:
            return
        self.isLoading = False
        try:
            if not isinstance(clip, AudioClip):
                raise PlaybackError(tr("playbackFailed", detail=tr("savedVoiceEmpty")))
            self.service.play(clip)
        except PlaybackError as error:
            self.stop()
            self.reportError(tr("playbackFailedTitle"), str(error))
            return
        self.isPlaying = True
        self.pollTimer.start()
        self.changed()
        self.reportStatus(tr("statusPlayingSavedVoice", name=profile.name))

    def onLoadFailed(self, request: int, message: str) -> None:
        if request != self.request or self.isClosed:
            return
        self.stop()
        self.reportError(tr("playbackFailedTitle"), message)

    def onStopClicked(self) -> None:
        self.stop()
        self.reportStatus(tr("statusSavedVoiceStopped"))

    def checkPlayback(self) -> None:
        if self.isPlaying and not self.service.isPlaying:
            finishedByItself = self.service.playback.ownsPlayback
            self.stop()
            if finishedByItself:
                self.reportStatus(tr("statusSavedVoiceStopped"))

    def stop(self) -> None:
        """End the preview, or cancel one that is still loading."""
        self.request += 1
        self.service.stop()
        self.isLoading = False
        self.isPlaying = False
        self.previewId = None
        self.pollTimer.stop()
        self.changed()

    def changed(self) -> None:
        self.updateButtons()
        self.previewChanged.emit(self.isActive)

    def onSelectionChanged(self) -> None:
        selected = self.selectedProfile()
        selectedId = None if selected is None else selected.profileId
        if self.isActive and selectedId != self.previewId:
            self.stop()
        self.updateButtons()

    def setRecording(self, recording: bool) -> None:
        self.isRecording = recording
        if recording:
            self.stop()
        self.updateButtons()

    def shutdown(self) -> None:
        self.isClosed = True
        self.stop()
        self.tasks.waitForAll()
