"""Choosing the cloning device (CPU or GPU) on the Voice tab, with GPU support install."""

from __future__ import annotations

from collections.abc import Callable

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

from voiceCloningStudio.models.voiceModels import DeviceInfo, DeviceInventory
from voiceCloningStudio.services import languageService
from voiceCloningStudio.services.backgroundTask import TaskTracker
from voiceCloningStudio.services.languageService import tr
from voiceCloningStudio.services.voiceCloning import deviceService, gpuSupportService
from voiceCloningStudio.services.voiceCloning.gpuSupportWorker import GpuSupportWorker
from voiceCloningStudio.ui.widgets.reportingView import ReportingView

downloadActionData = "__downloadGpuSupport__"


def formatGigabytes(sizeGb: float) -> str:
    text = f"{sizeGb:g}"
    if languageService.currentLanguage() == languageService.french:
        return text.replace(".", ",")
    return text


class DevicePickerView(ReportingView):
    """Compact Device: [combo] picker for the Voice tab, plus a collapsible install panel."""

    # Emitted with the active DeviceInfo whenever the selection changes or finishes loading.
    deviceChanged = Signal(object)

    def __init__(
        self,
        detector: Callable[[], DeviceInventory] | None = None,
        workerFactory: Callable[[QWidget], GpuSupportWorker] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.detector = detector or deviceService.detectDevices
        self.workerFactory = workerFactory or (lambda owner: GpuSupportWorker(owner))
        self.tasks = TaskTracker(self)
        self.installWorker: GpuSupportWorker | None = None
        self.inventory: DeviceInventory | None = None
        self.currentDevice: DeviceInfo | None = None
        self.isGenerating = False
        self.buildLayout()
        self.buildInstallPanel()
        self.retranslate()
        languageService.notifier.languageChanged.connect(self.onLanguageChanged)

    def buildLayout(self) -> None:
        self.deviceLabel = QLabel()
        self.deviceLabel.setObjectName("devicePickerLabel")
        self.deviceCombo = QComboBox()
        self.deviceCombo.setObjectName("deviceCombo")
        self.deviceCombo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        self.deviceCombo.setEnabled(False)
        self.deviceCombo.activated.connect(self.onItemActivated)
        self.deviceLabel.setBuddy(self.deviceCombo)

        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.deviceLabel)
        row.addWidget(self.deviceCombo)

    def buildInstallPanel(self) -> None:
        """Progress bar and Cancel button, placed below the top row only while installing."""
        self.installPanel = QWidget()
        self.installPanel.setObjectName("gpuInstallPanel")
        self.installPanel.setVisible(False)
        self.installProgress = QProgressBar()
        self.installProgress.setObjectName("gpuInstallProgress")
        self.cancelInstallButton = QPushButton()
        self.cancelInstallButton.setObjectName("cancelGpuInstallButton")
        self.cancelInstallButton.clicked.connect(self.onCancelInstallClicked)
        self.installDetailLabel = QLabel()
        self.installDetailLabel.setObjectName("gpuInstallDetailLabel")
        self.installDetailLabel.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )

        barRow = QHBoxLayout()
        barRow.setContentsMargins(0, 0, 0, 0)
        barRow.addWidget(self.installProgress, 1)
        barRow.addWidget(self.cancelInstallButton)
        panelLayout = QVBoxLayout(self.installPanel)
        panelLayout.setContentsMargins(0, 0, 0, 0)
        panelLayout.addLayout(barRow)
        panelLayout.addWidget(self.installDetailLabel)

    @property
    def isInstalling(self) -> bool:
        return self.installWorker is not None

    def retranslate(self) -> None:
        self.deviceLabel.setText(tr("devicePickerLabel"))
        self.deviceCombo.setToolTip(tr("devicePickerTooltip"))
        self.cancelInstallButton.setText(tr("gpuSupportCancelButton"))
        if self.inventory is None:
            self.deviceCombo.blockSignals(True)
            self.deviceCombo.clear()
            self.deviceCombo.addItem(tr("devicePickerChecking"), None)
            self.deviceCombo.blockSignals(False)
            return
        selectedId = self.currentDevice.deviceId if self.currentDevice is not None else "cpu"
        self.populateCombo(self.inventory, selectedId)

    def onLanguageChanged(self, _language: str) -> None:
        self.retranslate()

    def setGenerating(self, generating: bool) -> None:
        self.isGenerating = generating
        self.updateEnabled()

    def updateEnabled(self) -> None:
        ready = self.inventory is not None
        self.deviceCombo.setEnabled(ready and not self.isGenerating and not self.isInstalling)

    def setInventory(
        self, inventory: DeviceInventory, *, preferFirstGpu: bool = False
    ) -> DeviceInfo:
        self.inventory = inventory
        savedId = "" if preferFirstGpu else deviceService.loadSelectedDeviceId()
        chosen, fellBack = deviceService.chooseInitialDevice(inventory, savedId)
        self.currentDevice = chosen
        self.populateCombo(inventory, chosen.deviceId)
        self.updateEnabled()
        if fellBack:
            deviceService.saveSelectedDeviceId(chosen.deviceId)
            self.reportStatus(tr("deviceSavedGpuMissing"))
        self.deviceChanged.emit(chosen)
        return chosen

    def populateCombo(self, inventory: DeviceInventory, selectedId: str) -> None:
        self.deviceCombo.blockSignals(True)
        self.deviceCombo.clear()
        for device in inventory.devices:
            self.deviceCombo.addItem(deviceService.formatDeviceOption(device), device.deviceId)
        if inventory.gpuSupportNeeded:
            sizeText = formatGigabytes(inventory.gpuSupportSizeGb)
            self.deviceCombo.addItem(
                tr("deviceDownloadGpuSupport", size=sizeText),
                downloadActionData,
            )
        index = self.deviceCombo.findData(selectedId)
        self.deviceCombo.setCurrentIndex(index if index >= 0 else 0)
        self.deviceCombo.blockSignals(False)

    def restoreComboSelection(self) -> None:
        if self.currentDevice is None:
            return
        index = self.deviceCombo.findData(self.currentDevice.deviceId)
        if index >= 0:
            self.deviceCombo.blockSignals(True)
            self.deviceCombo.setCurrentIndex(index)
            self.deviceCombo.blockSignals(False)

    def onItemActivated(self, index: int) -> None:
        if self.inventory is None:
            return
        data = self.deviceCombo.itemData(index)
        if data == downloadActionData:
            self.restoreComboSelection()
            if self.askInstallGpuSupport(self.inventory):
                self.startInstall()
            return
        chosen = next((d for d in self.inventory.devices if d.deviceId == data), None)
        if chosen is None or chosen == self.currentDevice:
            return
        self.currentDevice = chosen
        deviceService.saveSelectedDeviceId(chosen.deviceId)
        self.reportStatus(tr("deviceSwitched", device=deviceService.describeDevice(chosen)))
        self.deviceChanged.emit(chosen)

    def askInstallGpuSupport(self, inventory: DeviceInventory) -> bool:
        gpus = ", ".join(inventory.detectedGpuNames) or "NVIDIA GPU"
        sizeText = formatGigabytes(inventory.gpuSupportSizeGb)
        answer = QMessageBox.question(
            self,
            tr("gpuSupportTitle"),
            tr(
                "gpuSupportQuestion",
                gpus=gpus,
                size=sizeText,
                path=gpuSupportService.gpuSupportDir(),
            ),
        )
        return answer == QMessageBox.StandardButton.Yes

    def startInstall(self) -> None:
        worker = self.workerFactory(self)
        worker.stepChanged.connect(self.onInstallStep)
        worker.lineReceived.connect(self.installDetailLabel.setText)
        worker.succeeded.connect(self.onInstallSucceeded)
        worker.failed.connect(
            lambda message: self.reportError(tr("gpuSupportFailedTitle"), message)
        )
        worker.cancelled.connect(lambda: self.reportStatus(tr("gpuSupportCancelled")))
        worker.finished.connect(self.onInstallFinished)
        self.installWorker = worker
        self.installProgress.setRange(0, 0)
        self.installDetailLabel.setText("")
        self.cancelInstallButton.setEnabled(True)
        self.installPanel.setVisible(True)
        self.updateEnabled()
        self.reportStatus(tr("gpuSupportStarted"))
        worker.start()

    def onInstallStep(self, index: int, total: int, stepKey: str) -> None:
        self.installProgress.setRange(0, total)
        self.installProgress.setValue(index - 1)
        self.reportStatus(tr("gpuSupportStep", index=index, total=total, step=tr(stepKey)))

    def onCancelInstallClicked(self) -> None:
        if self.installWorker is None:
            return
        self.installWorker.requestCancel()
        self.cancelInstallButton.setEnabled(False)
        self.reportStatus(tr("gpuSupportCancelling"))

    def onInstallSucceeded(self) -> None:
        self.reportStatus(tr("gpuSupportDone"))
        self.tasks.start(self.detector, self.onPostInstallDetected, self.onPostInstallFailed)

    def onPostInstallDetected(self, result: object) -> None:
        if not isinstance(result, DeviceInventory):
            return
        chosen = self.setInventory(result, preferFirstGpu=True)
        deviceService.saveSelectedDeviceId(chosen.deviceId)
        if chosen.isGpu:
            self.reportStatus(tr("gpuSupportReady", device=deviceService.describeDevice(chosen)))
        else:
            self.reportStatus(tr("gpuSupportNoGpuAfterInstall"))

    def onPostInstallFailed(self, message: str) -> None:
        self.reportError(tr("gpuSupportFailedTitle"), message)

    def onInstallFinished(self) -> None:
        if self.installWorker is not None:
            self.installWorker.deleteLater()
            self.installWorker = None
        self.installPanel.setVisible(False)
        self.cancelInstallButton.setEnabled(True)
        self.updateEnabled()

    def shutdown(self) -> None:
        if self.installWorker is not None:
            self.installWorker.requestCancel()
            self.installWorker.wait()
        self.tasks.waitForAll()
