"""Choosing the voice model, and installing the ones that are not installed yet."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from voiceCloningStudio.models.voiceModels import EngineInfo
from voiceCloningStudio.services import languageService
from voiceCloningStudio.services.languageService import tr
from voiceCloningStudio.services.voiceCloning.engines import engineCatalog
from voiceCloningStudio.services.voiceCloning.engines.engineSetupWorker import EngineSetupWorker
from voiceCloningStudio.ui.widgets.reportingView import ReportingView


class ModelPickerView(ReportingView):
    """Model list, its description, and an Install button for models not yet installed."""

    # The chosen model's id, or the same id again once it finishes installing.
    engineChanged = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setupWorker: EngineSetupWorker | None = None
        self.buildLayout()
        self.fillCombo(engineCatalog.loadSelectedEngine())
        self.retranslate()
        languageService.notifier.languageChanged.connect(self.onLanguageChanged)

    def buildLayout(self) -> None:
        self.modelLabel = QLabel()
        self.modelCombo = QComboBox()
        self.modelCombo.setObjectName("modelCombo")
        self.modelCombo.activated.connect(self.onModelChosen)
        self.modelLabel.setBuddy(self.modelCombo)
        self.installButton = QPushButton()
        self.installButton.setObjectName("installModelButton")
        self.installButton.clicked.connect(self.onInstallClicked)
        self.descriptionLabel = QLabel()
        self.descriptionLabel.setObjectName("modelDescriptionLabel")
        self.descriptionLabel.setWordWrap(True)
        self.installProgress = QProgressBar()
        self.installProgress.setObjectName("installProgress")
        self.installProgress.setVisible(False)
        self.installDetailLabel = QLabel()
        self.installDetailLabel.setVisible(False)
        # Long download lines must not widen the window.
        self.installDetailLabel.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )

        row = QHBoxLayout()
        row.addWidget(self.modelLabel)
        row.addWidget(self.modelCombo, 1)
        row.addWidget(self.installButton)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(row)
        layout.addWidget(self.descriptionLabel)
        layout.addWidget(self.installProgress)
        layout.addWidget(self.installDetailLabel)

    def fillCombo(self, selectId: str) -> None:
        self.modelCombo.blockSignals(True)
        self.modelCombo.clear()
        for info in engineCatalog.catalog:
            self.modelCombo.addItem(self.itemText(info), info.engineId)
        self.modelCombo.setCurrentIndex(max(self.modelCombo.findData(selectId), 0))
        self.modelCombo.blockSignals(False)

    def itemText(self, info: EngineInfo) -> str:
        if engineCatalog.isInstalled(info.engineId):
            return info.displayName
        return tr("modelNotInstalled", name=info.displayName)

    def retranslate(self) -> None:
        self.modelLabel.setText(tr("modelLabel"))
        self.modelCombo.setToolTip(tr("modelTooltip"))
        for index, info in enumerate(engineCatalog.catalog):
            self.modelCombo.setItemText(index, self.itemText(info))
        self.showSelection()

    def onLanguageChanged(self, _language: str) -> None:
        self.retranslate()

    def currentEngine(self) -> EngineInfo:
        return engineCatalog.findEngine(self.currentEngineId())

    def currentEngineId(self) -> str:
        data = self.modelCombo.currentData()
        return data if isinstance(data, str) else engineCatalog.defaultEngineId

    def isCurrentInstalled(self) -> bool:
        return engineCatalog.isInstalled(self.currentEngineId())

    @property
    def isInstalling(self) -> bool:
        return self.setupWorker is not None

    def licenseText(self) -> str:
        return tr(self.currentEngine().licenseKey)

    def showSelection(self) -> None:
        info = self.currentEngine()
        self.descriptionLabel.setText(tr(info.descriptionKey))
        installing = self.isInstalling
        self.installButton.setVisible(installing or not self.isCurrentInstalled())
        self.installButton.setText(tr("buttonCancelInstall") if installing else tr("buttonInstall"))
        self.modelCombo.setEnabled(not installing)

    def setGenerating(self, generating: bool) -> None:
        """No switching models in the middle of a generation."""
        self.modelCombo.setEnabled(not generating and not self.isInstalling)

    def onModelChosen(self, _index: int) -> None:
        engineCatalog.saveSelectedEngine(self.currentEngineId())
        self.showSelection()
        info = self.currentEngine()
        if not self.isCurrentInstalled():
            self.reportStatus(tr("modelNeedsInstall", name=info.displayName))
        self.engineChanged.emit(info.engineId)

    def askInstall(self, info: EngineInfo) -> bool:
        sizeGb = engineCatalog.estimatedInstallSizeGb(info.engineId)
        answer = QMessageBox.question(
            self,
            tr("installTitle", name=info.displayName),
            tr("installQuestion", name=info.displayName, size=f"{sizeGb:g}"),
        )
        return answer == QMessageBox.StandardButton.Yes

    def onInstallClicked(self) -> None:
        if self.setupWorker is not None:
            self.setupWorker.requestCancel()
            self.installButton.setEnabled(False)
            self.reportStatus(tr("installCancelling"))
            return
        info = self.currentEngine()
        if self.isCurrentInstalled() or not self.askInstall(info):
            return
        self.startInstall(info)

    def startInstall(self, info: EngineInfo) -> None:
        worker = EngineSetupWorker(info.engineId, self)
        worker.stepChanged.connect(self.onInstallStep)
        worker.lineReceived.connect(self.installDetailLabel.setText)
        worker.succeeded.connect(self.onInstalled)
        worker.failed.connect(
            lambda message: self.reportError(tr("installFailedTitle"), message)
        )
        worker.cancelled.connect(lambda: self.reportStatus(tr("installCancelled")))
        worker.finished.connect(self.onInstallFinished)
        self.setupWorker = worker
        self.installProgress.setRange(0, 0)
        self.installProgress.setVisible(True)
        self.installDetailLabel.setVisible(True)
        self.showSelection()
        self.reportStatus(tr("installStarted", name=info.displayName))
        worker.start()

    def onInstallStep(self, index: int, total: int, stepKey: str) -> None:
        name = engineCatalog.findEngine(self.setupWorkerEngineId()).displayName
        self.installProgress.setRange(0, total)
        self.installProgress.setValue(index - 1)
        self.reportStatus(tr("installStep", name=name, index=index, total=total, step=tr(stepKey)))

    def setupWorkerEngineId(self) -> str:
        worker = self.setupWorker
        return worker.engineId if worker is not None else self.currentEngineId()

    def onInstalled(self, engineId: str) -> None:
        self.fillCombo(self.currentEngineId())
        self.reportStatus(tr("installDone", name=engineCatalog.findEngine(engineId).displayName))
        self.engineChanged.emit(engineId)

    def onInstallFinished(self) -> None:
        if self.setupWorker is not None:
            self.setupWorker.deleteLater()
            self.setupWorker = None
        self.installProgress.setVisible(False)
        self.installDetailLabel.setVisible(False)
        self.installButton.setEnabled(True)
        self.retranslate()

    def shutdown(self) -> None:
        if self.setupWorker is not None:
            self.setupWorker.requestCancel()
            self.setupWorker.wait()
