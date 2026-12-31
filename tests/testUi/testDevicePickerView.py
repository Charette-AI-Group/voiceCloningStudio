"""UI tests for the Voice tab Device picker and GPU support download flow."""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QMessageBox

from voiceCloningStudio.models.voiceModels import DeviceInfo, DeviceInventory
from voiceCloningStudio.services import languageService
from voiceCloningStudio.services.voiceCloning import deviceService
from voiceCloningStudio.ui.mainWindow import MainWindow
from voiceCloningStudio.ui.voiceCloning.devicePickerView import (
    DevicePickerView,
    downloadActionData,
)


class FakeGpuWorker(QObject):
    stepChanged = Signal(int, int, str)
    lineReceived = Signal(str)
    succeeded = Signal()
    failed = Signal(str)
    cancelled = Signal()
    finished = Signal()

    def __init__(self, outcome: str = "succeed", errorText: str = "boom") -> None:
        super().__init__()
        self.outcome = outcome
        self.errorText = errorText
        self.started = False
        self.cancelRequested = False

    def start(self) -> None:
        self.started = True
        self.stepChanged.emit(1, 4, "setupStepEnvironment")
        self.lineReceived.emit("torch-2.6.0+cu124: 100 / 2415 MB")
        if self.outcome == "succeed":
            self.succeeded.emit()
            self.finished.emit()
        elif self.outcome == "fail":
            self.failed.emit(self.errorText)
            self.finished.emit()
        elif self.outcome == "cancel":
            self.cancelled.emit()
            self.finished.emit()

    def requestCancel(self) -> None:
        self.cancelRequested = True

    def wait(self) -> None:
        pass


def testCpuFirstFollowedByGpusAndSavedChoice(qtbot) -> None:
    picker = DevicePickerView()
    qtbot.addWidget(picker)
    inventory = DeviceInventory(
        devices=(
            DeviceInfo("cpu"),
            DeviceInfo("cuda", "NVIDIA TITAN RTX", index=0),
        )
    )

    picker.setInventory(inventory)

    items = [picker.deviceCombo.itemText(i) for i in range(picker.deviceCombo.count())]
    assert items == ["CPU", "GPU 0 - NVIDIA TITAN RTX"]
    assert picker.currentDevice == inventory.devices[1]

    # Switch to CPU and verify persistence.
    picker.deviceCombo.setCurrentIndex(0)
    picker.onItemActivated(0)
    assert picker.currentDevice == inventory.devices[0]
    assert deviceService.loadSelectedDeviceId() == "cpu"


def testFreshPcDownloadItemInEnglishAndFrench(qtbot) -> None:
    picker = DevicePickerView()
    qtbot.addWidget(picker)
    inventory = DeviceInventory(
        devices=(DeviceInfo("cpu"),),
        gpuSupportNeeded=True,
        detectedGpuNames=("NVIDIA GeForce RTX 4070",),
        gpuSupportSizeGb=2.7,
    )

    picker.setInventory(inventory)

    assert picker.deviceLabel.text() == "Device:"
    assert [picker.deviceCombo.itemText(i) for i in range(picker.deviceCombo.count())] == [
        "CPU",
        "Download GPU Support (about 2.7 GB)...",
    ]
    assert picker.deviceCombo.itemData(1) == downloadActionData

    languageService.setLanguage(languageService.french, persist=False)
    assert picker.deviceLabel.text() == "Appareil :"
    assert [picker.deviceCombo.itemText(i) for i in range(picker.deviceCombo.count())] == [
        "CPU",
        "Télécharger le support GPU (environ 2,7 Go)...",
    ]


def testDecliningDownloadSnapsBackToCpu(qtbot, monkeypatch) -> None:
    workers: list[FakeGpuWorker] = []
    picker = DevicePickerView(
        workerFactory=lambda _owner: workers.append(FakeGpuWorker()) or workers[-1]
    )
    qtbot.addWidget(picker)
    picker.setInventory(
        DeviceInventory(
            devices=(DeviceInfo("cpu"),),
            gpuSupportNeeded=True,
            detectedGpuNames=("NVIDIA TITAN RTX",),
            gpuSupportSizeGb=2.7,
        )
    )
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.No)

    picker.deviceCombo.setCurrentIndex(1)
    picker.onItemActivated(1)

    assert workers == []
    assert picker.deviceCombo.currentIndex() == 0
    assert picker.currentDevice.deviceId == "cpu"


def testConfirmingDownloadInstallsAndSelectsNewGpu(qtbot, monkeypatch) -> None:
    afterInventory = DeviceInventory(
        devices=(
            DeviceInfo("cpu"),
            DeviceInfo("cuda", "NVIDIA TITAN RTX", index=0, useGpuWorker=True),
        )
    )
    worker = FakeGpuWorker(outcome="succeed")
    picker = DevicePickerView(
        detector=lambda: afterInventory,
        workerFactory=lambda _owner: worker,
    )
    qtbot.addWidget(picker)
    picker.setInventory(
        DeviceInventory(
            devices=(DeviceInfo("cpu"),),
            gpuSupportNeeded=True,
            detectedGpuNames=("NVIDIA TITAN RTX",),
            gpuSupportSizeGb=2.7,
        )
    )
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)

    picker.deviceCombo.setCurrentIndex(1)
    picker.onItemActivated(1)

    assert worker.started
    qtbot.waitUntil(lambda: picker.currentDevice.isGpu, timeout=3000)
    assert picker.deviceCombo.currentText() == "GPU 0 - NVIDIA TITAN RTX"
    assert not picker.installPanel.isVisible()


def testFailedDownloadReportsErrorViaReportingView(qtbot, monkeypatch) -> None:
    worker = FakeGpuWorker(outcome="fail", errorText="Network dropped")
    picker = DevicePickerView(workerFactory=lambda _owner: worker)
    qtbot.addWidget(picker)
    picker.setInventory(
        DeviceInventory(
            devices=(DeviceInfo("cpu"),),
            gpuSupportNeeded=True,
            detectedGpuNames=("NVIDIA TITAN RTX",),
            gpuSupportSizeGb=2.7,
        )
    )
    errors: list[tuple[str, str]] = []
    picker.errorMessage.connect(lambda title, msg: errors.append((title, msg)))
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)

    picker.deviceCombo.setCurrentIndex(1)
    picker.onItemActivated(1)

    assert errors == [("GPU Support Install Failed", "Network dropped")]
    assert not picker.installPanel.isVisible()


def testSavedGpuMissingFallsBackToCpuWithStatusNote(qtbot) -> None:
    deviceService.saveSelectedDeviceId("cuda:0")
    picker = DevicePickerView()
    qtbot.addWidget(picker)
    statuses: list[str] = []
    picker.statusMessage.connect(statuses.append)

    picker.setInventory(DeviceInventory(devices=(DeviceInfo("cpu"),)))

    assert picker.currentDevice.deviceId == "cpu"
    assert any("not available" in message for message in statuses)


def testMainWindowStatusBarFollowsChoiceAndDisablesWhenBusy(qtbot, monkeypatch) -> None:
    inventory = DeviceInventory(
        devices=(
            DeviceInfo("cpu"),
            DeviceInfo("cuda", "NVIDIA TITAN RTX", index=0),
        )
    )
    monkeypatch.setattr(deviceService, "detectDevices", lambda: inventory)

    window = MainWindow()
    qtbot.addWidget(window)
    qtbot.waitUntil(lambda: window.device is not None, timeout=3000)

    assert window.deviceLabel.text() == "Device: GPU 0 - NVIDIA TITAN RTX"
    picker = window.voiceTab.devicePicker
    picker.deviceCombo.setCurrentIndex(0)
    picker.onItemActivated(0)
    assert window.deviceLabel.text() == "Device: CPU"
    assert window.generateView.device.deviceId == "cpu"

    window.generateView.generatingChanged.emit(True)
    assert not picker.deviceCombo.isEnabled()
    window.generateView.generatingChanged.emit(False)
    assert picker.deviceCombo.isEnabled()
