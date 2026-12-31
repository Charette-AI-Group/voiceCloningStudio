"""The Voice tab: the reference clip above, saved profiles below."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QVBoxLayout, QWidget

from voiceCloningStudio.services.voiceCloning.playbackService import PlaybackService
from voiceCloningStudio.services.voiceCloning.recorderService import RecorderService
from voiceCloningStudio.services.voiceCloning.voiceProfileService import VoiceProfileService
from voiceCloningStudio.ui.voiceCloning.referenceVoiceView import ReferenceVoiceView
from voiceCloningStudio.ui.voiceCloning.voiceProfilesView import VoiceProfilesView
from voiceCloningStudio.ui.widgets.reportingView import ReportingView


class VoiceTab(QWidget):
    """Composes the two voice views and wires them to each other."""

    # Passed through from ReferenceVoiceView: (WAV path or None, label).
    referenceReady = Signal(object, str)

    def __init__(
        self,
        recorder: RecorderService | None = None,
        playback: PlaybackService | None = None,
        profileService: VoiceProfileService | None = None,
        parent: QWidget | None = None,
        previewPlayback: PlaybackService | None = None,
    ) -> None:
        super().__init__(parent)
        self.referenceView = ReferenceVoiceView(recorder, playback)
        self.devicePicker = self.referenceView.devicePicker
        self.profilesView = VoiceProfilesView(
            lambda: self.referenceView.clip, profileService, previewPlayback=previewPlayback
        )

        layout = QVBoxLayout(self)
        # Spare height goes to the reference clip, whose Text To Read box grows;
        # the saved voices list is a fixed five rows.
        layout.addWidget(self.referenceView, 1)
        layout.addWidget(self.profilesView)
        layout.addWidget(self.referenceView.clipInfoLabel)
        self.referenceView.clipInfoLabel.show()

        self.referenceView.referenceReady.connect(self.referenceReady)
        self.referenceView.attachSaveButton(self.profilesView.saveButton)
        self.profilesView.canSave = lambda: self.referenceView.canSaveClip
        self.profilesView.clipSaveChanged.connect(self.referenceView.onClipSaveChanged)
        self.profilesView.profileChosen.connect(self.referenceView.useProfile)
        self.profilesView.profileRenamed.connect(self.referenceView.onProfileRenamed)
        self.profilesView.profileDeleted.connect(self.referenceView.onProfileDeleted)
        preview = self.profilesView.previewView
        self.referenceView.playbackStarting.connect(self.stopPreview)
        self.referenceView.recordingStarting.connect(self.stopPreview)
        self.referenceView.recordingChanged.connect(preview.setRecording)
        preview.previewChanged.connect(self.referenceView.setOtherPlaybackActive)

    def stopPreview(self, _starting: bool) -> None:
        self.profilesView.previewView.stop()

    def views(self) -> list[ReportingView]:
        return [self.referenceView, self.profilesView]

    def shutdown(self) -> None:
        self.devicePicker.shutdown()
        self.profilesView.previewView.stop()
        self.referenceView.shutdown()
        self.profilesView.shutdown()
