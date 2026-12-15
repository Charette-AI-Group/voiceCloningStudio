"""The reference clip: load a file or record one, then listen to it."""

from __future__ import annotations

from functools import partial
from pathlib import Path

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from voiceCloningStudio import appConfig
from voiceCloningStudio.models.voiceModels import AudioClip, VoiceProfile
from voiceCloningStudio.services.backgroundTask import TaskTracker
from voiceCloningStudio.services.voiceCloning import audioFileService
from voiceCloningStudio.services.voiceCloning.audioFileService import formatDuration
from voiceCloningStudio.services.voiceCloning.playbackService import (
    PlaybackError,
    PlaybackService,
)
from voiceCloningStudio.services.voiceCloning.recorderService import (
    RecorderService,
    RecordingError,
)
from voiceCloningStudio.ui.widgets.reportingView import ReportingView

noClipText = "No Reference Clip Loaded"
# Shorter than this is a slip of the button, not a voice sample.
minRecordingSeconds = 1.0


class ReferenceVoiceView(ReportingView):
    """Load, record, and play the voice to clone."""

    # (path of a WAV the model can read, or None when cleared; label for the user)
    referenceReady = Signal(object, str)

    def __init__(
        self,
        recorder: RecorderService | None = None,
        playback: PlaybackService | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.recorder = recorder or RecorderService()
        self.playback = playback or PlaybackService()
        self.tasks = TaskTracker(self)
        self.clip: AudioClip | None = None
        self.sourceLabel = ""
        self.referencePath: Path | None = None
        self.recordTimer = QTimer(self)
        self.recordTimer.setInterval(200)
        self.recordTimer.timeout.connect(self.onRecordTick)
        self.buildLayout()
        self.updateButtons()

    def buildLayout(self) -> None:
        self.loadButton = self.makeButton("Load Audio File...", "loadButton", self.onLoadClicked)
        self.recordButton = self.makeButton("Record", "recordButton", self.onRecordClicked)
        self.playButton = self.makeButton("Play", "playButton", self.onPlayClicked)
        self.stopButton = self.makeButton("Stop", "stopButton", self.playback.stop)
        self.recordTimeLabel = QLabel(formatDuration(0))
        self.recordTimeLabel.setObjectName("recordTimeLabel")
        self.clipInfoLabel = QLabel(noClipText)
        self.clipInfoLabel.setObjectName("clipInfoLabel")
        hintLabel = QLabel(
            f"Use {appConfig.minReferenceSeconds:g} to {appConfig.maxReferenceSeconds:g} "
            "seconds of clear speech from one person, with no music or background noise."
        )
        hintLabel.setWordWrap(True)

        buttons = QHBoxLayout()
        for widget in (self.loadButton, self.recordButton, self.recordTimeLabel,
                       self.playButton, self.stopButton):
            buttons.addWidget(widget)
        buttons.addStretch(1)

        group = QGroupBox("Reference Clip")
        groupLayout = QVBoxLayout(group)
        groupLayout.addLayout(buttons)
        groupLayout.addWidget(self.clipInfoLabel)
        groupLayout.addWidget(hintLabel)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(group)

    def makeButton(self, text: str, objectName: str, slot: object) -> QPushButton:
        button = QPushButton(text)
        button.setObjectName(objectName)
        button.clicked.connect(slot)
        return button

    def updateButtons(self) -> None:
        recording = self.recorder.isRecording
        hasClip = self.clip is not None
        self.loadButton.setEnabled(not recording)
        self.recordButton.setText("Stop Recording" if recording else "Record")
        self.playButton.setEnabled(hasClip and not recording)
        self.stopButton.setEnabled(hasClip and not recording)

    def askOpenPath(self) -> Path | None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Load Reference Audio", "", appConfig.audioFileFilter
        )
        return Path(path) if path else None

    def onLoadClicked(self) -> None:
        if self.recorder.isRecording:
            return
        path = self.askOpenPath()
        if path is None:
            return
        self.reportStatus(f"Loading {path.name}...")
        self.tasks.start(
            lambda: audioFileService.loadAudio(path),
            lambda clip: self.setClip(clip, path.name, None),
            partial(self.reportError, "Could Not Load Audio"),
        )

    def useProfile(self, profile: VoiceProfile) -> None:
        self.reportStatus(f'Loading voice profile "{profile.name}"...')
        self.tasks.start(
            lambda: audioFileService.loadAudio(profile.audioPath),
            lambda clip: self.setClip(clip, profile.name, profile.audioPath),
            partial(self.reportError, "Could Not Load Voice Profile"),
        )

    def setClip(self, clip: AudioClip, label: str, referencePath: Path | None) -> None:
        """Show the clip; a clip with no file of its own gets a working copy first."""
        self.clip = clip
        self.sourceLabel = label
        self.clipInfoLabel.setText(f"{label} - {formatDuration(clip.durationSeconds)}")
        self.updateButtons()
        if referencePath is not None:
            self.publishReference(referencePath)
            return
        self.tasks.start(
            lambda: audioFileService.saveWav(clip, appConfig.workingReferenceFile),
            self.publishReference,
            partial(self.reportError, "Could Not Prepare The Reference Clip"),
        )

    def publishReference(self, path: object) -> None:
        if self.clip is None or not isinstance(path, Path):
            return
        self.referencePath = path
        self.referenceReady.emit(path, self.sourceLabel)
        self.reportStatus(
            audioFileService.referenceAdvice(self.clip.durationSeconds, self.sourceLabel)
        )

    def onProfileRenamed(self, profile: VoiceProfile) -> None:
        if self.referencePath == profile.audioPath and self.clip is not None:
            self.sourceLabel = profile.name
            self.clipInfoLabel.setText(
                f"{profile.name} - {formatDuration(self.clip.durationSeconds)}"
            )
            self.referenceReady.emit(profile.audioPath, profile.name)

    def onProfileDeleted(self, profile: VoiceProfile) -> None:
        if self.referencePath == profile.audioPath:
            self.clearClip()

    def clearClip(self) -> None:
        self.playback.stop()
        self.clip = None
        self.sourceLabel = ""
        self.referencePath = None
        self.clipInfoLabel.setText(noClipText)
        self.updateButtons()
        self.referenceReady.emit(None, "")

    def onRecordClicked(self) -> None:
        if self.recorder.isRecording:
            self.stopRecording()
            return
        self.playback.stop()
        try:
            self.recorder.start()
        except RecordingError as error:
            self.reportError("Recording Failed", str(error))
            return
        self.recordTimeLabel.setText(formatDuration(0))
        self.recordTimer.start()
        self.updateButtons()
        self.reportStatus("Recording... Speak naturally, then press Stop Recording.")

    def onRecordTick(self) -> None:
        elapsed = self.recorder.elapsedSeconds
        self.recordTimeLabel.setText(formatDuration(elapsed))
        if elapsed >= appConfig.maxRecordSeconds:
            self.stopRecording()

    def stopRecording(self) -> None:
        self.recordTimer.stop()
        clip = self.recorder.stop()
        self.recordTimeLabel.setText(formatDuration(clip.durationSeconds))
        self.updateButtons()
        if clip.durationSeconds < minRecordingSeconds:
            self.reportStatus(
                "The recording was too short to use. Try again and speak for "
                f"{appConfig.minReferenceSeconds:g} to {appConfig.maxReferenceSeconds:g} seconds."
            )
            return
        self.setClip(clip, "Microphone Recording", None)

    def onPlayClicked(self) -> None:
        if self.clip is None:
            return
        try:
            self.playback.play(self.clip)
        except PlaybackError as error:
            self.reportError("Playback Failed", str(error))

    def shutdown(self) -> None:
        self.recordTimer.stop()
        if self.recorder.isRecording:
            self.recorder.stop()
        self.playback.stop()
        self.tasks.waitForAll()
