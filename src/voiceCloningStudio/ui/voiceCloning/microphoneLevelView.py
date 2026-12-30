"""The Microphone Level slider, its meter, and the Test Microphone button."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from PySide6.QtCore import QEvent, Qt, QTimer
from PySide6.QtGui import QHideEvent
from PySide6.QtWidgets import QGridLayout, QLabel, QPushButton, QSlider, QWidget

from voiceCloningStudio import appConfig
from voiceCloningStudio.models.levelModels import LevelZone
from voiceCloningStudio.models.voiceModels import MicrophoneInfo
from voiceCloningStudio.services import languageService
from voiceCloningStudio.services.languageService import tr
from voiceCloningStudio.services.voiceCloning import inputLevelService
from voiceCloningStudio.services.voiceCloning.levelMonitorService import LevelMonitorService
from voiceCloningStudio.services.voiceCloning.recorderService import RecordingError
from voiceCloningStudio.ui.widgets.levelMeter import LevelMeter
from voiceCloningStudio.ui.widgets.reportingView import ReportingView

zoneKeys = {
    LevelZone.silent: "levelSilent",
    LevelZone.tooLow: "levelTooLow",
    LevelZone.good: "levelGood",
    LevelZone.tooLoud: "levelTooLoud",
}
meterIntervalMs = 50


class MicrophoneLevelView(ReportingView):
    """Sets the gain of what is recorded and shows the level after that gain."""

    def __init__(
        self,
        recorder: Any,
        currentMicrophone: Callable[[], MicrophoneInfo | None],
        monitor: LevelMonitorService | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.recorder = recorder
        self.currentMicrophone = currentMicrophone
        self.monitor = monitor or LevelMonitorService()
        self.isRecording = False
        self.isAvailable = False
        self.meterTimer = QTimer(self)
        self.meterTimer.setInterval(meterIntervalMs)
        self.meterTimer.timeout.connect(self.onMeterTick)
        self.buildLayout()
        self.onGainChanged(self.levelSlider.value(), save=False)
        self.retranslate()
        languageService.notifier.languageChanged.connect(self.onLanguageChanged)

    def buildLayout(self) -> None:
        self.levelLabel = QLabel()
        self.levelSlider = QSlider(Qt.Orientation.Horizontal)
        self.levelSlider.setObjectName("microphoneLevelSlider")
        low, high = appConfig.microphoneGainRangeDb
        step = appConfig.microphoneGainStepDb
        self.levelSlider.setRange(round(low / step), round(high / step))
        self.levelSlider.setSingleStep(1)
        self.levelSlider.setPageStep(6)  # 3 dB
        self.levelSlider.setValue(round(inputLevelService.loadGainDb() / step))
        self.levelSlider.valueChanged.connect(self.onGainChanged)
        self.levelLabel.setBuddy(self.levelSlider)
        self.valueLabel = QLabel()
        self.valueLabel.setObjectName("microphoneLevelValue")
        self.valueLabel.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.testButton = QPushButton()
        self.testButton.setObjectName("testMicrophoneButton")
        self.testButton.clicked.connect(self.onTestClicked)
        self.meter = LevelMeter()
        self.meter.setObjectName("levelMeter")
        self.zoneLabel = QLabel()
        self.zoneLabel.setObjectName("levelZoneLabel")

        layout = QGridLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.levelLabel, 0, 0)
        layout.addWidget(self.levelSlider, 0, 1)
        layout.addWidget(self.valueLabel, 0, 2)
        layout.addWidget(self.testButton, 0, 3)
        layout.addWidget(self.meter, 1, 1)
        layout.addWidget(self.zoneLabel, 1, 2, 1, 2)
        layout.setColumnStretch(1, 1)
        self.updateControls()

    def retranslate(self) -> None:
        self.levelLabel.setText(tr("microphoneLevelLabel"))
        tooltip = tr("microphoneLevelTooltip")
        self.levelSlider.setToolTip(tooltip)
        self.levelLabel.setToolTip(tooltip)
        self.valueLabel.setToolTip(tooltip)
        self.meter.setToolTip(tr("microphoneMeterTooltip"))
        self.showValue()
        self.updateControls()
        self.showZone()

    def onLanguageChanged(self, _language: str) -> None:
        self.retranslate()

    def formatValue(self, position: int) -> str:
        decibels = position * appConfig.microphoneGainStepDb
        number = "0" if decibels == 0 else f"{decibels:+g}"
        if languageService.currentLanguage() == languageService.french:
            number = number.replace(".", ",")
        return tr("microphoneLevelDecibels", value=number)

    def fixValueWidth(self) -> None:
        metrics = self.valueLabel.fontMetrics()
        width = max(
            metrics.horizontalAdvance(self.formatValue(position))
            for position in range(self.levelSlider.minimum(), self.levelSlider.maximum() + 1)
        )
        self.valueLabel.setFixedWidth(width + 4)

    def showValue(self) -> None:
        self.fixValueWidth()
        self.valueLabel.setText(self.formatValue(self.levelSlider.value()))

    def onGainChanged(self, position: int, save: bool = True) -> None:
        decibels = position * appConfig.microphoneGainStepDb
        gain = inputLevelService.dbToGain(decibels)
        self.recorder.gain = gain
        self.monitor.gain = gain
        self.showValue()
        if save:
            inputLevelService.saveGainDb(decibels)

    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        if event.type() in (QEvent.Type.FontChange, QEvent.Type.StyleChange):
            if hasattr(self, "valueLabel"):
                self.fixValueWidth()

    def onTestClicked(self) -> None:
        if self.monitor.isRunning:
            self.stopTest()
        else:
            self.startTest()

    def startTest(self) -> None:
        try:
            self.monitor.start(self.currentMicrophone())
        except RecordingError as error:
            self.reportError(tr("microphoneTestFailedTitle"), str(error))
            return
        self.startMeter()
        self.updateControls()
        self.reportStatus(tr("statusMicrophoneTest"))

    def stopTest(self) -> None:
        if not self.monitor.isRunning:
            return
        self.monitor.stop()
        if not self.isRecording:
            self.stopMeter()
        self.updateControls()

    def restartTest(self) -> None:
        """Another microphone was chosen: a running test moves to it."""
        if self.monitor.isRunning:
            self.stopTest()
            self.startTest()

    def setRecording(self, recording: bool) -> None:
        if recording:
            self.stopTest()
        self.isRecording = recording
        if recording:
            self.startMeter()
        else:
            self.stopMeter()
        self.updateControls()

    def setAvailable(self, available: bool) -> None:
        """False while there is no microphone, or while the list is being read again."""
        self.isAvailable = available
        if not available:
            self.stopTest()
        self.updateControls()

    def startMeter(self) -> None:
        self.meter.reset()
        self.meterTimer.start()
        self.showZone()

    def stopMeter(self) -> None:
        self.meterTimer.stop()
        self.meter.reset()
        self.showZone()

    def onMeterTick(self) -> None:
        source = self.recorder if self.isRecording else self.monitor
        self.meter.showPeak(source.level.take())
        self.showZone()

    def showZone(self) -> None:
        if not self.meterTimer.isActive():
            self.zoneLabel.setText("")
            return
        zone = inputLevelService.levelZone(self.meter.ballistics.held)
        self.zoneLabel.setText(tr(zoneKeys[zone]))

    def updateControls(self) -> None:
        running = self.monitor.isRunning
        self.testButton.setText(tr("buttonStopTest" if running else "buttonTestMicrophone"))
        self.testButton.setEnabled(running or (self.isAvailable and not self.isRecording))

    def hideEvent(self, event: QHideEvent) -> None:
        # The microphone is not left open behind another tab or a minimized window.
        self.stopTest()
        super().hideEvent(event)

    def shutdown(self) -> None:
        self.stopTest()
        self.meterTimer.stop()
