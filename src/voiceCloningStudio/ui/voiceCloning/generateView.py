"""The Generate tab: script, speed, model, consent, then generate and export.

Spoken Language, next to the Model list, chooses English, French, or Quebec
French. It starts as the interface language and follows Options > Language.
"""

from __future__ import annotations

import datetime
import time
from pathlib import Path

from PySide6.QtCore import Signal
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
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from voiceCloningStudio import appConfig
from voiceCloningStudio.models.voiceModels import (
    AudioClip,
    DeviceInfo,
    GeneratedInfo,
    SynthesisRequest,
)
from voiceCloningStudio.services import languageService
from voiceCloningStudio.services.backgroundTask import TaskTracker
from voiceCloningStudio.services.languageService import tr
from voiceCloningStudio.services.voiceCloning import (
    audioFileService,
    exportService,
    spokenLanguageService,
    voiceFolderService,
)
from voiceCloningStudio.services.voiceCloning.audioFileService import formatDuration
from voiceCloningStudio.services.voiceCloning.engines import engineCatalog
from voiceCloningStudio.services.voiceCloning.playbackService import (
    PlaybackError,
    PlaybackService,
)
from voiceCloningStudio.services.voiceCloning.synthesisService import SynthesisService
from voiceCloningStudio.services.voiceCloning.synthesisWorker import SynthesisWorker
from voiceCloningStudio.ui.voiceCloning.modelPickerView import ModelPickerView
from voiceCloningStudio.ui.widgets.reportingView import ReportingView


class GenerateView(ReportingView):
    """Speaks the script in the chosen voice on a background worker."""

    generatingChanged = Signal(bool)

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
        self.referenceLabel = ""
        self.device: DeviceInfo | None = None
        self.result: AudioClip | None = None
        self.resultInfo: GeneratedInfo | None = None
        self.pendingSource: tuple[str, str] = ("", "")
        self.startedAt = 0.0

        layout = QVBoxLayout(self)
        layout.addWidget(self.buildScriptGroup(), 1)
        layout.addWidget(self.buildGenerateGroup())
        layout.addWidget(self.buildResultGroup())
        self.retranslate()
        self.updateControls()
        languageService.notifier.languageChanged.connect(self.onLanguageChanged)

    def buildScriptGroup(self) -> QGroupBox:
        self.voiceLabel = QLabel()
        self.voiceLabel.setObjectName("voiceLabel")
        self.voiceLabel.setWordWrap(True)
        self.scriptEdit = QPlainTextEdit()
        self.scriptEdit.setObjectName("scriptEdit")
        self.speedLabel = QLabel()
        self.speedSpin = QDoubleSpinBox()
        self.speedSpin.setObjectName("speedSpin")
        self.speedSpin.setRange(appConfig.speedMinimum, appConfig.speedMaximum)
        self.speedSpin.setSingleStep(0.05)
        self.speedSpin.setDecimals(2)
        self.speedSpin.setSuffix("x")
        self.speedSpin.setValue(appConfig.defaultSpeed)

        options = QHBoxLayout()
        options.addWidget(self.speedLabel)
        options.addWidget(self.speedSpin)
        options.addStretch(1)
        self.scriptGroup = QGroupBox()
        groupLayout = QVBoxLayout(self.scriptGroup)
        groupLayout.addWidget(self.voiceLabel)
        groupLayout.addWidget(self.scriptEdit, 1)
        groupLayout.addLayout(options)
        return self.scriptGroup

    def buildGenerateGroup(self) -> QGroupBox:
        self.modelPicker = ModelPickerView()
        self.modelPicker.statusMessage.connect(self.statusMessage)
        self.modelPicker.errorMessage.connect(self.errorMessage)
        self.modelPicker.engineChanged.connect(self.onEngineChanged)
        self.consentCheck = QCheckBox()
        self.consentCheck.setObjectName("consentCheck")
        self.consentCheck.toggled.connect(self.updateControls)
        self.licenseLabel = QLabel()
        self.licenseLabel.setWordWrap(True)
        self.generateButton = QPushButton()
        self.generateButton.setObjectName("generateButton")
        self.generateButton.clicked.connect(self.onGenerateClicked)
        self.cancelButton = QPushButton()
        self.cancelButton.setObjectName("cancelButton")
        self.cancelButton.clicked.connect(self.onCancelClicked)
        self.progressBar = QProgressBar()
        self.progressBar.setObjectName("progressBar")
        self.progressBar.setRange(0, 1)
        self.progressBar.setValue(0)

        row = QHBoxLayout()
        row.addWidget(self.generateButton)
        row.addWidget(self.cancelButton)
        row.addWidget(self.progressBar, 1)
        self.generateGroup = QGroupBox()
        self.spokenLanguageLabel = QLabel()
        self.spokenLanguageCombo = QComboBox()
        self.spokenLanguageCombo.setObjectName("spokenLanguageCombo")
        self.spokenLanguageCombo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToContents)
        self.spokenLanguageCombo.setMinimumWidth(220)
        self.spokenLanguageCombo.setSizePolicy(
            QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.spokenLanguageLabel.setBuddy(self.spokenLanguageCombo)
        self.spokenLanguageCombo.activated.connect(self.onSpokenLanguageChosen)
        self.spokenNoteLabel = QLabel()
        self.spokenNoteLabel.setObjectName("spokenNoteLabel")
        self.spokenNoteLabel.setWordWrap(True)
        self.spokenNoteLabel.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        spokenRow = QHBoxLayout()
        spokenRow.addWidget(self.spokenLanguageLabel)
        spokenRow.addWidget(self.spokenLanguageCombo)
        spokenRow.addSpacing(12)
        spokenRow.addWidget(self.spokenNoteLabel, 1)
        spokenRow.addStretch(0)
        self.spokenLanguage = spokenLanguageService.loadSpokenLanguage()

        groupLayout = QVBoxLayout(self.generateGroup)
        groupLayout.addLayout(spokenRow)
        groupLayout.addWidget(self.modelPicker)
        groupLayout.addWidget(self.consentCheck)
        groupLayout.addWidget(self.licenseLabel)
        groupLayout.addLayout(row)
        return self.generateGroup

    def buildResultGroup(self) -> QGroupBox:
        self.resultInfoLabel = QLabel()
        self.resultInfoLabel.setObjectName("resultInfoLabel")
        self.playResultButton = QPushButton()
        self.playResultButton.clicked.connect(self.onPlayResultClicked)
        self.stopResultButton = QPushButton()
        self.stopResultButton.clicked.connect(self.playback.stop)
        self.exportButton = QPushButton()
        self.exportButton.clicked.connect(self.onExportClicked)
        self.ffmpegLabel = QLabel()
        self.ffmpegLabel.setWordWrap(True)

        row = QHBoxLayout()
        for widget in (self.playResultButton, self.stopResultButton, self.exportButton):
            row.addWidget(widget)
        row.addStretch(1)
        self.resultGroup = QGroupBox()
        groupLayout = QVBoxLayout(self.resultGroup)
        groupLayout.addWidget(self.resultInfoLabel)
        groupLayout.addLayout(row)
        groupLayout.addWidget(self.ffmpegLabel)
        return self.resultGroup

    def retranslate(self) -> None:
        self.scriptGroup.setTitle(tr("groupScript"))
        self.generateGroup.setTitle(tr("groupGenerate"))
        self.resultGroup.setTitle(tr("groupResult"))
        self.showVoice()
        self.scriptEdit.setPlaceholderText(tr("scriptPlaceholder"))
        self.fillSpokenLanguages()
        self.speedLabel.setText(tr("speedLabel"))
        self.consentCheck.setText(tr("consentCheck"))
        self.consentCheck.setToolTip(tr("consentTooltip"))
        self.showModel()
        self.generateButton.setText(tr("buttonGenerate"))
        self.cancelButton.setText(tr("buttonCancel"))
        self.progressBar.setFormat(tr("progressFormat"))
        self.showResultInfo()
        self.playResultButton.setText(tr("buttonPlayResult"))
        self.stopResultButton.setText(tr("buttonStop"))
        self.exportButton.setText(tr("buttonExport"))
        hasFfmpeg = audioFileService.findFfmpeg() is not None
        self.ffmpegLabel.setText(tr("ffmpegAvailable") if hasFfmpeg else tr("ffmpegMissing"))

    def onLanguageChanged(self, language: str) -> None:
        # Options > Language also switches the spoken language, as before.
        self.spokenLanguage = language
        spokenLanguageService.saveSpokenLanguage(language)
        self.retranslate()

    def fillSpokenLanguages(self) -> None:
        combo = self.spokenLanguageCombo
        combo.blockSignals(True)
        combo.clear()
        for spoken, key in (
            (spokenLanguageService.english, "spokenEnglish"),
            (spokenLanguageService.french, "spokenFrench"),
            (spokenLanguageService.quebecFrench, "spokenQuebecFrench"),
        ):
            combo.addItem(tr(key), spoken)
        combo.setCurrentIndex(max(0, combo.findData(self.spokenLanguage)))
        combo.blockSignals(False)
        self.spokenLanguageLabel.setText(tr("spokenLanguageLabel"))
        self.showSpokenNote()

    def onSpokenLanguageChosen(self, index: int) -> None:
        self.spokenLanguage = self.spokenLanguageCombo.itemData(index)
        spokenLanguageService.saveSpokenLanguage(self.spokenLanguage)
        self.showSpokenNote()

    def showSpokenNote(self) -> None:
        """Say honestly what Quebec French does with the chosen model."""
        quebec = self.spokenLanguage == spokenLanguageService.quebecFrench
        self.spokenNoteLabel.setVisible(quebec)
        if not quebec:
            return
        if self.modelPicker.currentEngineId() == spokenLanguageService.quebecModelEngineId:
            self.spokenNoteLabel.setText(tr("spokenQuebecNoteF5"))
        else:
            self.spokenNoteLabel.setText(tr("spokenQuebecNoteSame"))

    def showModel(self) -> None:
        """The licence note and the speed setting follow the chosen model."""
        self.licenseLabel.setText(self.modelPicker.licenseText())
        supportsSpeed = self.modelPicker.currentEngine().supportsSpeed
        self.speedSpin.setToolTip(tr("speedTooltip") if supportsSpeed else tr("speedUnsupported"))

    def onEngineChanged(self, _engineId: str) -> None:
        self.showModel()
        self.showSpokenNote()
        self.updateControls()

    def showVoice(self) -> None:
        if self.referencePath is None:
            self.voiceLabel.setText(tr("voiceNone"))
        else:
            self.voiceLabel.setText(tr("voiceSelected", label=self.referenceLabel))

    def showResultInfo(self) -> None:
        if self.result is None:
            self.resultInfoLabel.setText(tr("noResult"))
        else:
            length = formatDuration(self.result.durationSeconds)
            self.resultInfoLabel.setText(tr("resultInfo", length=length))

    def updateControls(self) -> None:
        running = self.worker is not None
        self.generateButton.setEnabled(self.consentCheck.isChecked() and not running)
        self.cancelButton.setEnabled(running)
        for widget in (self.scriptEdit, self.consentCheck, self.spokenLanguageCombo):
            widget.setEnabled(not running)
        supportsSpeed = self.modelPicker.currentEngine().supportsSpeed
        self.speedSpin.setEnabled(supportsSpeed and not running)
        self.modelPicker.setGenerating(running)
        hasResult = self.result is not None
        self.playResultButton.setEnabled(hasResult and not running)
        self.stopResultButton.setEnabled(hasResult)
        self.exportButton.setEnabled(hasResult and not running)

    def setReference(self, path: object, label: str) -> None:
        self.referencePath = path if isinstance(path, Path) else None
        self.referenceLabel = label if self.referencePath else ""
        self.showVoice()

    def setDevice(self, device: DeviceInfo) -> None:
        self.device = device

    def missingInputGuidance(self) -> str | None:
        if self.referencePath is None:
            return tr("guidanceNoVoice")
        if not self.scriptEdit.toPlainText().strip():
            return tr("guidanceNoText")
        if self.device is None:
            return tr("guidanceNoDevice")
        if not self.modelPicker.isCurrentInstalled():
            return tr("modelNeedsInstall", name=self.modelPicker.currentEngine().displayName)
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
            language=self.spokenLanguage,
            referencePath=self.referencePath,
            speed=self.speedSpin.value(),
            engineId=self.modelPicker.currentEngineId(),
            referenceMark=voiceFolderService.mark(),
        )
        self.startWorker(request, self.device)

    def startWorker(self, request: SynthesisRequest, device: DeviceInfo) -> None:
        self.pendingSource = (
            self.referenceLabel,
            engineCatalog.findEngine(request.engineId).displayName,
        )
        worker = SynthesisWorker(self.synthesisService, request, device, parent=self)
        worker.statusChanged.connect(self.reportStatus)
        worker.progressChanged.connect(self.onProgress)
        worker.succeeded.connect(self.onGenerated)
        worker.failed.connect(
            lambda message: self.reportError(tr("generationFailedTitle"), message)
        )
        worker.cancelled.connect(lambda: self.reportStatus(tr("generationCancelled")))
        worker.finished.connect(self.onWorkerFinished)
        self.worker = worker
        self.generatingChanged.emit(True)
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
        voiceName, modelName = self.pendingSource
        self.resultInfo = GeneratedInfo(
            voiceName, modelName, datetime.datetime.now())
        self.showResultInfo()
        length = formatDuration(clip.durationSeconds)
        took = formatDuration(time.monotonic() - self.startedAt)
        self.reportStatus(tr("generationDone", length=length, took=took))

    def onWorkerFinished(self) -> None:
        if self.worker is not None:
            self.worker.deleteLater()
            self.worker = None
        self.generatingChanged.emit(False)
        self.updateControls()

    def onCancelClicked(self) -> None:
        if self.worker is None:
            return
        self.worker.requestCancel()
        self.cancelButton.setEnabled(False)
        self.reportStatus(tr("cancelling"))

    def onPlayResultClicked(self) -> None:
        if self.result is None:
            return
        try:
            self.playback.play(self.result)
        except PlaybackError as error:
            self.reportError(tr("playbackFailedTitle"), str(error))

    def askExportPath(self) -> Path | None:
        wavFilter = tr("exportFilterWav")
        filters = wavFilter
        if audioFileService.findFfmpeg() is not None:
            filters += ";;" + tr("exportFilterMp3")
        info = self.resultInfo
        if info is None:
            info = GeneratedInfo(
                self.referenceLabel,
                self.modelPicker.currentEngine().displayName,
                datetime.datetime.now(),
            )
        try:
            default = str(exportService.defaultExportPath(info))
        except OSError as error:
            self.reportError(tr("exportFailedTitle"), str(error))
            return None
        path, chosenFilter = QFileDialog.getSaveFileName(
            self, tr("exportDialogTitle"), default, filters
        )
        if not path:
            return None
        result = Path(path)
        if not result.suffix:
            result = result.with_suffix(".wav" if chosenFilter == wavFilter else ".mp3")
        return result

    def onExportClicked(self) -> None:
        if self.result is None:
            self.reportStatus(tr("exportNothing"))
            return
        path = self.askExportPath()
        if path is None:
            return
        clip = self.result
        self.tasks.start(
            lambda: audioFileService.exportAudio(clip, path),
            lambda saved: self.reportStatus(tr("exported", path=saved)),
            lambda message: self.reportError(tr("exportFailedTitle"), message),
        )

    def clearScript(self) -> None:
        self.scriptEdit.clear()
        self.scriptEdit.setFocus()
        self.reportStatus(tr("scriptCleared"))

    def shutdown(self) -> None:
        if self.worker is not None:
            self.worker.requestCancel()
            self.worker.wait()
        self.playback.stop()
        self.modelPicker.shutdown()
        self.tasks.waitForAll()
        self.synthesisService.shutdown()
