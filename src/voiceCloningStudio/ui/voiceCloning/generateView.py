"""The Generate tab: script, language, speed, consent, then generate and export."""

from __future__ import annotations

import time
from functools import partial
from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from voiceCloningStudio import appConfig
from voiceCloningStudio.models.voiceModels import AudioClip, DeviceInfo, SynthesisRequest
from voiceCloningStudio.services.backgroundTask import TaskTracker
from voiceCloningStudio.services.voiceCloning import audioFileService
from voiceCloningStudio.services.voiceCloning.audioFileService import formatDuration
from voiceCloningStudio.services.voiceCloning.playbackService import (
    PlaybackError,
    PlaybackService,
)
from voiceCloningStudio.services.voiceCloning.synthesisService import SynthesisService
from voiceCloningStudio.services.voiceCloning.synthesisWorker import SynthesisWorker
from voiceCloningStudio.ui.widgets.reportingView import ReportingView

noVoiceText = "Voice: None Selected (Choose One On The Voice Tab)"


class GenerateView(ReportingView):
    """Speaks the script in the chosen voice on a background worker."""

    def __init__(
        self,
        synthesisService: SynthesisService | None = None,
        playback: PlaybackService | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.synthesisService = synthesisService or SynthesisService()
        self.playback = playback or PlaybackService()
        self.tasks = TaskTracker(self)
        self.worker: SynthesisWorker | None = None
        self.referencePath: Path | None = None
        self.device: DeviceInfo | None = None
        self.result: AudioClip | None = None
        self.startedAt = 0.0

        layout = QVBoxLayout(self)
        layout.addWidget(self.buildScriptGroup(), 1)
        layout.addWidget(self.buildGenerateGroup())
        layout.addWidget(self.buildResultGroup())
        self.updateControls()

    def buildScriptGroup(self) -> QGroupBox:
        self.voiceLabel = QLabel(noVoiceText)
        self.voiceLabel.setObjectName("voiceLabel")
        self.voiceLabel.setWordWrap(True)
        self.scriptEdit = QPlainTextEdit()
        self.scriptEdit.setObjectName("scriptEdit")
        self.scriptEdit.setPlaceholderText("Type or paste the text you want the voice to say...")
        self.languageCombo = QComboBox()
        self.languageCombo.setObjectName("languageCombo")
        for code, label in appConfig.languageChoices.items():
            self.languageCombo.addItem(label, code)
        self.languageCombo.setCurrentIndex(self.languageCombo.findData(appConfig.defaultLanguage))
        self.speedSpin = QDoubleSpinBox()
        self.speedSpin.setObjectName("speedSpin")
        self.speedSpin.setRange(appConfig.speedMinimum, appConfig.speedMaximum)
        self.speedSpin.setSingleStep(0.05)
        self.speedSpin.setDecimals(2)
        self.speedSpin.setSuffix("x")
        self.speedSpin.setValue(appConfig.defaultSpeed)

        options = QHBoxLayout()
        options.addWidget(QLabel("Language:"))
        options.addWidget(self.languageCombo)
        options.addSpacing(16)
        options.addWidget(QLabel("Speed:"))
        options.addWidget(self.speedSpin)
        options.addStretch(1)
        group = QGroupBox("Script")
        groupLayout = QVBoxLayout(group)
        groupLayout.addWidget(self.voiceLabel)
        groupLayout.addWidget(self.scriptEdit, 1)
        groupLayout.addLayout(options)
        return group

    def buildGenerateGroup(self) -> QGroupBox:
        self.consentCheck = QCheckBox("I Have Permission To Clone This Voice")
        self.consentCheck.setObjectName("consentCheck")
        self.consentCheck.toggled.connect(self.updateControls)
        licenseLabel = QLabel(appConfig.modelLicenseNote)
        licenseLabel.setWordWrap(True)
        self.generateButton = QPushButton("Generate Speech")
        self.generateButton.setObjectName("generateButton")
        self.generateButton.clicked.connect(self.onGenerateClicked)
        self.cancelButton = QPushButton("Cancel")
        self.cancelButton.setObjectName("cancelButton")
        self.cancelButton.clicked.connect(self.onCancelClicked)
        self.progressBar = QProgressBar()
        self.progressBar.setObjectName("progressBar")
        self.progressBar.setRange(0, 1)
        self.progressBar.setValue(0)
        self.progressBar.setFormat("%v / %m")

        row = QHBoxLayout()
        row.addWidget(self.generateButton)
        row.addWidget(self.cancelButton)
        row.addWidget(self.progressBar, 1)
        group = QGroupBox("Generate")
        groupLayout = QVBoxLayout(group)
        groupLayout.addWidget(self.consentCheck)
        groupLayout.addWidget(licenseLabel)
        groupLayout.addLayout(row)
        return group

    def buildResultGroup(self) -> QGroupBox:
        self.resultInfoLabel = QLabel("No Result Yet")
        self.resultInfoLabel.setObjectName("resultInfoLabel")
        self.playResultButton = QPushButton("Play Result")
        self.playResultButton.clicked.connect(self.onPlayResultClicked)
        self.stopResultButton = QPushButton("Stop")
        self.stopResultButton.clicked.connect(self.playback.stop)
        self.exportButton = QPushButton("Export...")
        self.exportButton.clicked.connect(self.onExportClicked)
        hasFfmpeg = audioFileService.findFfmpeg() is not None
        self.ffmpegLabel = QLabel(
            "WAV And MP3 Export Available" if hasFfmpeg
            else "MP3 Export Needs ffmpeg, Which Was Not Found - WAV Only"
        )

        self.ffmpegLabel.setWordWrap(True)

        row = QHBoxLayout()
        for widget in (self.playResultButton, self.stopResultButton, self.exportButton):
            row.addWidget(widget)
        row.addStretch(1)
        group = QGroupBox("Result")
        groupLayout = QVBoxLayout(group)
        groupLayout.addWidget(self.resultInfoLabel)
        groupLayout.addLayout(row)
        groupLayout.addWidget(self.ffmpegLabel)
        return group

    def updateControls(self) -> None:
        running = self.worker is not None
        self.generateButton.setEnabled(self.consentCheck.isChecked() and not running)
        self.cancelButton.setEnabled(running)
        for widget in (self.scriptEdit, self.languageCombo, self.speedSpin, self.consentCheck):
            widget.setEnabled(not running)
        hasResult = self.result is not None
        self.playResultButton.setEnabled(hasResult and not running)
        self.stopResultButton.setEnabled(hasResult)
        self.exportButton.setEnabled(hasResult and not running)

    def setReference(self, path: object, label: str) -> None:
        self.referencePath = path if isinstance(path, Path) else None
        self.voiceLabel.setText(f"Voice: {label}" if self.referencePath else noVoiceText)

    def setDevice(self, device: DeviceInfo) -> None:
        self.device = device

    def missingInputGuidance(self) -> str | None:
        if self.referencePath is None:
            return "Choose a voice first: load, record, or pick a profile on the Voice tab."
        if not self.scriptEdit.toPlainText().strip():
            return "Type the text you want the voice to say."
        if self.device is None:
            return "Still checking for a graphics card. Try again in a moment."
        return None

    def onGenerateClicked(self) -> None:
        if self.worker is not None or not self.consentCheck.isChecked():
            return
        guidance = self.missingInputGuidance()
        if guidance or self.referencePath is None or self.device is None:
            self.reportStatus(guidance or "")
            return
        request = SynthesisRequest(
            text=self.scriptEdit.toPlainText(),
            language=str(self.languageCombo.currentData()),
            referencePath=self.referencePath,
            speed=self.speedSpin.value(),
        )
        self.startWorker(request, self.device)

    def startWorker(self, request: SynthesisRequest, device: DeviceInfo) -> None:
        worker = SynthesisWorker(self.synthesisService, request, device, parent=self)
        worker.statusChanged.connect(self.reportStatus)
        worker.progressChanged.connect(self.onProgress)
        worker.succeeded.connect(self.onGenerated)
        worker.failed.connect(partial(self.reportError, "Generation Failed"))
        worker.cancelled.connect(lambda: self.reportStatus("Generation cancelled."))
        worker.finished.connect(self.onWorkerFinished)
        self.worker = worker
        self.playback.stop()
        self.progressBar.setRange(0, 1)
        self.progressBar.setValue(0)
        self.startedAt = time.monotonic()
        self.updateControls()
        worker.start()

    def onProgress(self, done: int, total: int) -> None:
        self.progressBar.setRange(0, max(total, 1))
        self.progressBar.setValue(done)

    def onGenerated(self, clip: object) -> None:
        if not isinstance(clip, AudioClip):
            return
        self.result = clip
        length = formatDuration(clip.durationSeconds)
        took = formatDuration(time.monotonic() - self.startedAt)
        self.resultInfoLabel.setText(f"Result: {length}")
        self.reportStatus(f"Done: {length} of speech in {took}. Press Play Result to listen.")

    def onWorkerFinished(self) -> None:
        if self.worker is not None:
            self.worker.deleteLater()
            self.worker = None
        self.updateControls()

    def onCancelClicked(self) -> None:
        if self.worker is None:
            return
        self.worker.requestCancel()
        self.cancelButton.setEnabled(False)
        self.reportStatus("Cancelling after the current sentence...")

    def onPlayResultClicked(self) -> None:
        if self.result is None:
            return
        try:
            self.playback.play(self.result)
        except PlaybackError as error:
            self.reportError("Playback Failed", str(error))

    def askExportPath(self) -> Path | None:
        filters = "WAV Audio (*.wav)"
        if audioFileService.findFfmpeg() is not None:
            filters += ";;MP3 Audio (*.mp3)"
        default = str(Path.home() / "Documents" / "Cloned Speech.wav")
        path, chosenFilter = QFileDialog.getSaveFileName(self, "Export Result", default, filters)
        if not path:
            return None
        result = Path(path)
        if not result.suffix:
            result = result.with_suffix(".mp3" if "mp3" in chosenFilter.lower() else ".wav")
        return result

    def onExportClicked(self) -> None:
        if self.result is None:
            self.reportStatus("Generate speech first, then export it.")
            return
        path = self.askExportPath()
        if path is None:
            return
        clip = self.result
        self.tasks.start(
            lambda: audioFileService.exportAudio(clip, path),
            lambda saved: self.reportStatus(f"Exported to {saved}"),
            partial(self.reportError, "Export Failed"),
        )

    def clearScript(self) -> None:
        self.scriptEdit.clear()
        self.scriptEdit.setFocus()
        self.reportStatus("Script cleared.")

    def shutdown(self) -> None:
        if self.worker is not None:
            self.worker.requestCancel()
            self.worker.wait()
        self.playback.stop()
        self.tasks.waitForAll()
