"""The reference clip: load a file (File > Load Audio File...) or record one, then listen."""

from __future__ import annotations

import threading
from collections.abc import Callable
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
from voiceCloningStudio.models.voiceModels import (
    AudioClip,
    ClipSaveState,
    MicrophoneList,
    VoiceProfile,
)
from voiceCloningStudio.services import languageService
from voiceCloningStudio.services.backgroundTask import TaskTracker
from voiceCloningStudio.services.languageService import tr
from voiceCloningStudio.services.voiceCloning import audioFileService, voiceFolderService
from voiceCloningStudio.services.voiceCloning.audioFileService import formatDuration
from voiceCloningStudio.services.voiceCloning.levelMonitorService import LevelMonitorService
from voiceCloningStudio.services.voiceCloning.playbackService import (
    PlaybackError,
    PlaybackService,
)
from voiceCloningStudio.services.voiceCloning.recorderService import (
    RecorderService,
    RecordingError,
)
from voiceCloningStudio.ui.voiceCloning.devicePickerView import DevicePickerView
from voiceCloningStudio.ui.voiceCloning.microphoneLevelView import MicrophoneLevelView
from voiceCloningStudio.ui.voiceCloning.microphonePickerView import MicrophonePickerView
from voiceCloningStudio.ui.voiceCloning.readAloudView import ReadAloudView
from voiceCloningStudio.ui.widgets.hintLabel import HintLabel
from voiceCloningStudio.ui.widgets.playStopButton import PlayStopButton
from voiceCloningStudio.ui.widgets.reportingView import ReportingView

# Shorter than this is a slip of the button, not a voice sample.
minRecordingSeconds = 1.0
# The label a recording gets; a key, so it follows the interface language.
recordingLabelKey = "microphoneRecording"
pollIntervalMs = 100


class ReferenceVoiceView(ReportingView):
    """Load, record, and play the voice to clone."""

    # (path of a WAV the model can read, or None when cleared; label for the user)
    referenceReady = Signal(object, str)
    # An audio file chosen by the user became the clip (its file name).
    audioFileLoaded = Signal(str)
    # Recording started (True) or stopped (False); loading a file waits meanwhile.
    recordingChanged = Signal(bool)
    # The clip information changed: whether there is a clip (shown at the bottom).
    clipAvailabilityChanged = Signal(bool)
    # The reference clip is about to play (True).
    playbackStarting = Signal(bool)
    # The microphone is about to open, so no sound should be playing.
    recordingStarting = Signal(bool)

    def __init__(
        self,
        recorder: RecorderService | None = None,
        playback: PlaybackService | None = None,
        microphoneLister: Callable[[bool], MicrophoneList] | None = None,
        parent: QWidget | None = None,
        levelMonitor: LevelMonitorService | None = None,
    ) -> None:
        super().__init__(parent)
        self.levelMonitor = levelMonitor
        self.microphoneLister = microphoneLister
        self.recorder = recorder or RecorderService()
        self.playback = playback or PlaybackService()
        self.tasks = TaskTracker(self)
        self.clipRevision = 0
        # All recordings share one working file; keep their writes from overlapping.
        self.workingCopyLock = threading.Lock()
        self.clip: AudioClip | None = None
        self.sourceLabel = ""
        self.sourceLabelKey: str | None = None
        self.otherPlaybackActive = False
        self.isPlaying = False
        self.playbackTimer = QTimer(self)
        self.playbackTimer.setInterval(pollIntervalMs)
        self.playbackTimer.timeout.connect(self.checkPlayback)
        # A new recording or a loaded file can be saved once; a chosen saved voice cannot.
        self.clipIsUnsaved = False
        self.isSavingClip = False
        self.saveButton: QPushButton | None = None
        self.referencePath: Path | None = None
        self.recordTimer = QTimer(self)
        self.recordTimer.setInterval(200)
        self.recordTimer.timeout.connect(self.onRecordTick)
        self.buildLayout()
        self.retranslate()
        languageService.notifier.languageChanged.connect(self.onLanguageChanged)

    def buildLayout(self) -> None:
        self.microphonePicker = MicrophonePickerView(self.microphoneLister)
        self.microphonePicker.statusMessage.connect(self.statusMessage)
        self.microphonePicker.errorMessage.connect(self.errorMessage)
        self.levelView = MicrophoneLevelView(
            self.recorder, self.microphonePicker.currentMicrophone, self.levelMonitor
        )
        self.levelView.statusMessage.connect(self.statusMessage)
        self.levelView.errorMessage.connect(self.errorMessage)
        self.levelView.setAvailable(self.microphonePicker.isReady)
        self.microphonePicker.availabilityChanged.connect(self.onMicrophoneAvailability)
        self.microphonePicker.microphoneChanged.connect(self.levelView.restartTest)
        self.readAloudView = ReadAloudView()
        self.recordButton = self.makeButton("recordButton", self.onRecordClicked)
        self.playStopButton = PlayStopButton()
        self.playStopButton.setObjectName("playStopButton")
        self.playStopButton.clicked.connect(self.onPlayStopClicked)
        self.recordTimeLabel = QLabel(formatDuration(0))
        self.recordTimeLabel.setObjectName("recordTimeLabel")
        # The Voice tab shows this below Saved Voices.
        self.clipInfoLabel = QLabel(self)
        self.clipInfoLabel.setObjectName("clipInfoLabel")
        self.clipInfoLabel.hide()
        self.hintLabel = HintLabel()
        self.hintLabel.setObjectName("hintLabel")
        self.devicePicker = DevicePickerView()
        self.devicePicker.statusMessage.connect(self.statusMessage)
        self.devicePicker.errorMessage.connect(self.errorMessage)

        buttons = QHBoxLayout()
        self.clipButtons = buttons
        for widget in (self.recordButton, self.recordTimeLabel, self.playStopButton):
            buttons.addWidget(widget)
        buttons.addStretch(1)

        self.group = QGroupBox()
        groupLayout = QVBoxLayout(self.group)
        groupLayout.addWidget(self.microphonePicker)
        groupLayout.addWidget(self.levelView)
        groupLayout.addWidget(self.readAloudView, 1)
        groupLayout.addLayout(buttons)
        topRow = QHBoxLayout()
        topRow.setContentsMargins(0, 0, 0, 0)
        topRow.addWidget(self.hintLabel, 1)
        topRow.addWidget(self.devicePicker)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(topRow)
        layout.addWidget(self.devicePicker.installPanel)
        layout.addWidget(self.group, 1)

    def attachSaveButton(self, button: QPushButton) -> None:
        """Put Save Voice... right after Play/Stop."""
        self.saveButton = button
        index = self.clipButtons.indexOf(self.playStopButton)
        self.clipButtons.insertWidget(index + 1, button)
        self.updateButtons()

    @property
    def canSaveClip(self) -> bool:
        return (
            self.clip is not None
            and self.clipIsUnsaved
            and not self.isSavingClip
            and not self.recorder.isRecording
        )

    def onClipSaveChanged(self, state: ClipSaveState) -> None:
        if state.clip is not self.clip:
            return  # Another clip became current while this one was being saved.
        self.isSavingClip = state.isSaving
        if state.isSaved:
            self.clipIsUnsaved = False
        self.updateButtons()

    def makeButton(self, objectName: str, slot: object) -> QPushButton:
        button = QPushButton()
        button.setObjectName(objectName)
        button.clicked.connect(slot)
        return button

    def retranslate(self) -> None:
        self.group.setTitle(tr("groupReferenceClip"))
        self.playStopButton.retranslate()
        self.hintLabel.setText(tr(
            "referenceHint",
            min=f"{appConfig.minReferenceSeconds:g}",
            max=f"{appConfig.maxReferenceSeconds:g}",
        ))
        self.showClipInfo()
        self.updateButtons()

    def onLanguageChanged(self, _language: str) -> None:
        self.retranslate()
        # A recording's label is itself translated, so the Generate tab hears again.
        if self.sourceLabelKey and self.referencePath is not None:
            self.referenceReady.emit(self.referencePath, self.displayLabel())

    def displayLabel(self) -> str:
        return tr(self.sourceLabelKey) if self.sourceLabelKey else self.sourceLabel

    def showClipInfo(self) -> None:
        if self.clip is None:
            self.clipInfoLabel.setText(tr("noReferenceClip"))
        else:
            length = formatDuration(self.clip.durationSeconds)
            self.clipInfoLabel.setText(f"{self.displayLabel()} - {length}")
        self.clipAvailabilityChanged.emit(self.clip is not None)

    def updateButtons(self) -> None:
        recording = self.recorder.isRecording
        hasClip = self.clip is not None
        self.recordButton.setEnabled(recording or self.microphonePicker.isReady)
        self.recordButton.setText(tr("buttonStopRecording") if recording else tr("buttonRecord"))
        self.playStopButton.setPlaying(self.isPlaying)
        self.playStopButton.setEnabled(hasClip and not recording)
        if self.saveButton is not None:
            self.saveButton.setEnabled(self.canSaveClip)

    def setOtherPlaybackActive(self, active: bool) -> None:
        """Saved Voices is playing; Reference Clip's Stop must not end that sound."""
        if active and not self.otherPlaybackActive:
            self.playback.stop()
            self.endPlayback()
        self.otherPlaybackActive = active
        self.updateButtons()

    def onMicrophoneAvailability(self, available: bool) -> None:
        self.levelView.setAvailable(available)
        if hasattr(self, "playStopButton"):  # The picker reports once before the buttons exist.
            self.updateButtons()

    def askOpenPath(self) -> Path | None:
        path, _ = QFileDialog.getOpenFileName(
            self, tr("loadDialogTitle"), "", tr("audioFileFilter")
        )
        return Path(path) if path else None

    def loadAudioFile(self) -> None:
        """Ask for an audio file and make it the clip; File > Load Audio File... calls this."""
        if self.recorder.isRecording:
            return
        path = self.askOpenPath()
        if path is None:
            return
        self.reportStatus(tr("statusLoadingFile", name=path.name))
        self.tasks.start(
            lambda: audioFileService.loadAudio(path),
            lambda clip: self.onAudioFileLoaded(clip, path),
            lambda message: self.reportError(tr("errorLoadAudioTitle"), message),
        )

    def onAudioFileLoaded(self, clip: object, path: Path) -> None:
        if not isinstance(clip, AudioClip):
            return
        self.setClip(clip, path.name, None)
        self.audioFileLoaded.emit(path.name)

    def useProfile(self, profile: VoiceProfile) -> None:
        self.reportStatus(tr("statusLoadingProfile", name=profile.name))
        since = voiceFolderService.mark()

        def current() -> tuple[Path, str]:
            change = voiceFolderService.followProfile(profile.profileId, since)
            if change is None:
                return profile.audioPath, profile.name
            return change.newPath, change.newName

        def load() -> AudioClip:
            try:
                return audioFileService.loadAudio(current()[0])
            except audioFileService.AudioFileError:
                latest = current()[0]
                if latest.is_file():
                    return audioFileService.loadAudio(latest)
                raise

        def use(clip: object) -> None:
            path, name = current()
            self.setClip(clip, name, path)

        self.tasks.start(
            load,
            use,
            lambda message: self.reportError(tr("errorLoadProfileTitle"), message),
        )

    def setClip(
        self,
        clip: AudioClip,
        label: str,
        referencePath: Path | None,
        labelKey: str | None = None,
    ) -> None:
        """Show the clip; a clip with no file of its own gets a working copy first."""
        self.clipRevision += 1
        self.clip = clip
        self.clipIsUnsaved = referencePath is None
        self.isSavingClip = False
        self.sourceLabel = label
        self.sourceLabelKey = labelKey
        self.showClipInfo()
        self.updateButtons()
        if referencePath is not None:
            self.publishReference(referencePath)
            return
        # Read now, not when the background task runs, so it cannot change under it.
        target = appConfig.workingReferenceFile
        revision = self.clipRevision

        def saveWorkingCopy() -> Path:
            with self.workingCopyLock:
                if revision != self.clipRevision:
                    return target
                return audioFileService.saveWav(clip, target)

        def publishWorkingCopy(path: object) -> None:
            # The user may have chosen a saved voice while this copy was being written.
            if revision == self.clipRevision:
                self.publishReference(path)

        def reportFailure(message: str) -> None:
            if revision == self.clipRevision:
                self.reportError(tr("errorPrepareReferenceTitle"), message)

        self.tasks.start(saveWorkingCopy, publishWorkingCopy, reportFailure)

    def publishReference(self, path: object) -> None:
        if self.clip is None or not isinstance(path, Path):
            return
        self.referencePath = path
        label = self.displayLabel()
        self.referenceReady.emit(path, label)
        self.reportStatus(audioFileService.referenceAdvice(self.clip.durationSeconds, label))

    def onProfileRenamed(self, previous: VoiceProfile, profile: VoiceProfile) -> None:
        if self.referencePath == previous.audioPath and self.clip is not None:
            self.referencePath = profile.audioPath
            self.sourceLabel = profile.name
            self.sourceLabelKey = None
            self.showClipInfo()
            self.referenceReady.emit(profile.audioPath, profile.name)

    def onProfileDeleted(self, profile: VoiceProfile) -> None:
        if self.referencePath == profile.audioPath:
            self.clearClip()

    def clearClip(self) -> None:
        self.clipRevision += 1
        self.playback.stop()
        self.endPlayback()
        self.clip = None
        self.clipIsUnsaved = False
        self.isSavingClip = False
        self.sourceLabel = ""
        self.sourceLabelKey = None
        self.referencePath = None
        self.showClipInfo()
        self.updateButtons()
        self.referenceReady.emit(None, "")

    def onRecordClicked(self) -> None:
        if self.recorder.isRecording:
            self.stopRecording()
            return
        self.recordingStarting.emit(True)
        self.playback.stop()
        self.levelView.stopTest()
        self.endPlayback()
        try:
            self.recorder.start(self.microphonePicker.currentMicrophone())
        except RecordingError as error:
            self.updateButtons()
            self.reportError(tr("recordingFailedTitle"), str(error))
            return
        self.microphonePicker.setRecording(True)
        self.levelView.setRecording(True)
        self.recordingChanged.emit(True)
        self.recordTimeLabel.setText(formatDuration(0))
        self.recordTimer.start()
        self.updateButtons()
        self.reportStatus(tr("statusRecording"))

    def onRecordTick(self) -> None:
        elapsed = self.recorder.elapsedSeconds
        self.recordTimeLabel.setText(formatDuration(elapsed))
        if elapsed >= appConfig.maxRecordSeconds:
            self.stopRecording()

    def stopRecording(self) -> None:
        self.recordTimer.stop()
        clip = self.recorder.stop()
        self.microphonePicker.setRecording(False)
        self.levelView.setRecording(False)
        self.recordingChanged.emit(False)
        self.recordTimeLabel.setText(formatDuration(clip.durationSeconds))
        self.updateButtons()
        if clip.durationSeconds < minRecordingSeconds:
            self.reportStatus(tr(
                "recordingTooShort",
                min=f"{appConfig.minReferenceSeconds:g}",
                max=f"{appConfig.maxReferenceSeconds:g}",
            ))
            return
        self.setClip(clip, tr(recordingLabelKey), None, labelKey=recordingLabelKey)

    def onPlayStopClicked(self) -> None:
        if self.isPlaying:
            self.onStopPlaybackClicked()
        else:
            self.onPlayClicked()

    def onStopPlaybackClicked(self) -> None:
        wasPlaying = self.isPlaying
        if not self.otherPlaybackActive and self.isPlaying:
            self.playback.stop()
        self.endPlayback()
        if wasPlaying:
            self.reportStatus(tr("statusReferenceStopped"))
        self.updateButtons()

    def onPlayClicked(self) -> None:
        if self.clip is None:
            return
        self.playbackStarting.emit(True)
        try:
            self.playback.play(self.clip)
        except PlaybackError as error:
            self.endPlayback()
            self.updateButtons()
            self.reportError(tr("playbackFailedTitle"), str(error))
            return
        self.isPlaying = self.playback.isPlaying
        if self.isPlaying:
            self.playbackTimer.start()
            self.reportStatus(tr("statusPlayingReference", name=self.displayLabel()))
        else:
            self.reportStatus(tr("statusReferenceStopped"))
        self.updateButtons()

    def checkPlayback(self) -> None:
        if self.isPlaying and not self.playback.isPlaying:
            finished = not self.otherPlaybackActive
            owner = getattr(self.playback, "ownsPlayback", True)
            self.endPlayback()
            self.updateButtons()
            if finished and owner:
                self.reportStatus(tr("statusReferenceStopped"))

    def endPlayback(self) -> None:
        self.isPlaying = False
        self.playbackTimer.stop()

    def closeEvent(self, event) -> None:
        self.shutdown()
        super().closeEvent(event)

    def shutdown(self) -> None:
        self.endPlayback()
        self.recordTimer.stop()
        if self.recorder.isRecording:
            self.recorder.stop()
        self.playback.stop()
        self.levelView.shutdown()
        self.microphonePicker.shutdown()
        self.readAloudView.shutdown()
        self.tasks.waitForAll()
