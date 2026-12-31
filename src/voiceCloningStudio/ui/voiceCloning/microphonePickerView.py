"""Choosing the microphone to record with, and looking again for new ones."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QPushButton, QWidget

from voiceCloningStudio.models.voiceModels import MicrophoneInfo, MicrophoneList
from voiceCloningStudio.services import languageService
from voiceCloningStudio.services.backgroundTask import TaskTracker
from voiceCloningStudio.services.languageService import tr
from voiceCloningStudio.services.voiceCloning import microphoneService
from voiceCloningStudio.ui.widgets.reportingView import ReportingView

MicrophoneLister = Callable[[bool], MicrophoneList]


class MicrophonePickerView(ReportingView):
    """A list of the PC's microphones with a Refresh button beside it."""

    # Whether recording can start: microphones found and no scan running.
    availabilityChanged = Signal(bool)
    # The user picked another microphone in the list.
    microphoneChanged = Signal()

    def __init__(
        self, lister: MicrophoneLister | None = None, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.lister = lister or microphoneService.listMicrophones
        self.tasks = TaskTracker(self)
        self.microphones = MicrophoneList()
        self.hasLoaded = False
        self.isScanning = False
        self.isRecording = False
        self.buildLayout()
        self.retranslate()
        languageService.notifier.languageChanged.connect(self.onLanguageChanged)
        self.refresh(rescan=False)

    def buildLayout(self) -> None:
        self.microphoneLabel = QLabel()
        self.microphoneCombo = QComboBox()
        self.microphoneCombo.setObjectName("microphoneCombo")
        # Long device names must not widen the window; the popup shows them whole.
        self.microphoneCombo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self.microphoneCombo.setMinimumContentsLength(20)
        self.microphoneCombo.activated.connect(self.onMicrophoneChosen)
        self.microphoneLabel.setBuddy(self.microphoneCombo)
        self.refreshButton = QPushButton()
        self.refreshButton.setObjectName("refreshMicrophonesButton")
        self.refreshButton.clicked.connect(self.onRefreshClicked)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.microphoneLabel)
        layout.addWidget(self.microphoneCombo, 1)
        layout.addWidget(self.refreshButton)

    def retranslate(self) -> None:
        self.microphoneLabel.setText(tr("microphoneLabel"))
        self.microphoneCombo.setToolTip(tr("microphoneTooltip"))
        self.refreshButton.setText(tr("buttonRefresh"))
        self.refreshButton.setToolTip(tr("refreshTooltip"))
        self.fillCombo(self.selectedName())

    def onLanguageChanged(self, _language: str) -> None:
        self.retranslate()

    @property
    def isReady(self) -> bool:
        return self.hasLoaded and bool(self.microphones.microphones) and not self.isScanning

    def selectedName(self) -> str:
        """The chosen microphone's name; "" for the system default."""
        data = self.microphoneCombo.currentData()
        return data if isinstance(data, str) else ""

    def currentMicrophone(self) -> MicrophoneInfo | None:
        """The microphone to record with; None means the system default."""
        name = self.selectedName()
        return self.microphones.find(name) if name else None

    def fillCombo(self, wantedName: str) -> None:
        combo = self.microphoneCombo
        combo.blockSignals(True)
        combo.clear()
        if not self.hasLoaded:
            combo.addItem(tr("microphoneSearching"), "")
        elif not self.microphones.microphones:
            combo.addItem(tr("microphoneNone"), "")
        else:
            default = self.microphones.defaultMicrophone
            if default is None:
                combo.addItem(tr("microphoneSystemDefault"), "")
            else:
                combo.addItem(tr("microphoneSystemDefaultNamed", name=default.name), "")
            for microphone in self.microphones.microphones:
                combo.addItem(microphone.name, microphone.name)
                combo.setItemData(combo.count() - 1, microphone.name, Qt.ItemDataRole.ToolTipRole)
            combo.setCurrentIndex(max(combo.findData(wantedName), 0))
        combo.blockSignals(False)
        self.updateControls()

    def updateControls(self) -> None:
        idle = not self.isScanning and not self.isRecording
        self.microphoneCombo.setEnabled(idle and bool(self.microphones.microphones))
        self.refreshButton.setEnabled(idle)
        self.availabilityChanged.emit(self.isReady)

    def setRecording(self, recording: bool) -> None:
        """No rescans while recording: a rescan restarts the audio system."""
        self.isRecording = recording
        self.updateControls()

    def onRefreshClicked(self) -> None:
        self.refresh(rescan=True)

    def refresh(self, rescan: bool = True) -> None:
        if self.isScanning or self.isRecording:
            return
        self.isScanning = True
        self.updateControls()
        if rescan:
            self.reportStatus(tr("microphoneScanning"))
        self.tasks.start(
            lambda: self.lister(rescan),
            lambda result: self.onListed(result, rescan),
            self.onListFailed,
        )

    def onListed(self, result: object, rescanned: bool) -> None:
        self.isScanning = False
        self.hasLoaded = True
        self.microphones = result if isinstance(result, MicrophoneList) else MicrophoneList()
        wantedName = microphoneService.loadPreferredName()
        self.fillCombo(wantedName)
        self.reportListStatus(wantedName, rescanned)

    def reportListStatus(self, wantedName: str, rescanned: bool) -> None:
        count = len(self.microphones.microphones)
        if count == 0:
            self.reportStatus(tr("microphoneNoneFound"))
        elif wantedName and self.microphones.find(wantedName) is None:
            self.reportStatus(tr("microphoneMissing", name=wantedName))
        elif rescanned:
            self.reportStatus(tr("microphonesFound", count=count))

    def onListFailed(self, message: str) -> None:
        self.isScanning = False
        self.hasLoaded = True
        self.microphones = MicrophoneList()
        self.fillCombo("")
        self.reportError(tr("microphoneListFailedTitle"), message)

    def onMicrophoneChosen(self, _index: int) -> None:
        microphoneService.savePreferredName(self.selectedName())
        self.microphoneChanged.emit()
        self.reportStatus(tr("microphoneChosen", name=self.microphoneCombo.currentText()))

    def closeEvent(self, event) -> None:
        self.shutdown()
        super().closeEvent(event)

    def shutdown(self) -> None:
        self.tasks.waitForAll()
