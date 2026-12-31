"""Main application window."""

from __future__ import annotations

from functools import partial

from PySide6.QtCore import QUrl
from PySide6.QtGui import (
    QAction,
    QActionGroup,
    QCloseEvent,
    QDesktopServices,
    QKeySequence,
)
from PySide6.QtWidgets import (
    QLabel,
    QMainWindow,
    QMessageBox,
)

from voiceCloningStudio import appConfig
from voiceCloningStudio.models.voiceModels import DeviceInfo, DeviceInventory
from voiceCloningStudio.services import languageService, themeService, windowStateService
from voiceCloningStudio.services.backgroundTask import TaskTracker
from voiceCloningStudio.services.languageService import tr
from voiceCloningStudio.services.manualWorker import ManualWorker
from voiceCloningStudio.services.voiceCloning import deviceService
from voiceCloningStudio.ui.dialogs.aboutDialog import showAbout
from voiceCloningStudio.ui.dialogs.errorDialog import showError
from voiceCloningStudio.ui.dialogs.manualViewer import ManualViewer
from voiceCloningStudio.ui.voiceCloning.generateView import GenerateView
from voiceCloningStudio.ui.voiceCloning.voiceTab import VoiceTab
from voiceCloningStudio.ui.widgets.fullWidthTabWidget import FullWidthTabWidget
from voiceCloningStudio.ui.widgets.reportingView import ReportingView
from voiceCloningStudio.ui.widgets.websiteView import WebsiteView

# Menu text keys, so the menus can be rebuilt in another language.
themeTextKeys = {
    themeService.systemTheme: "themeSystem",
    themeService.lightTheme: "themeLight",
    themeService.darkTheme: "themeDark",
}
languageTextKeys = {
    languageService.english: "languageEnglish",
    languageService.french: "languageFrench",
}


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(appConfig.windowTitle)
        self.resize(appConfig.defaultWindowWidth, appConfig.defaultWindowHeight)
        self.manualWorker: ManualWorker | None = None
        self.manualViewer: ManualViewer | None = None
        self.tasks = TaskTracker(self)

        self.voiceTab = VoiceTab()
        self.generateView = GenerateView()
        self.device: DeviceInfo | None = None
        self.buildMenuBar()
        self.buildTabs()
        self.buildDeviceLabel()
        self.retranslate()
        self.showStatus(tr("statusReady"))
        self.restoreWindow()
        languageService.notifier.languageChanged.connect(self.onLanguageChanged)
        self.startDeviceCheck()

    def retranslate(self) -> None:
        """Every text this window owns, in the current language."""
        self.fileMenu.setTitle(tr("menuFile"))
        self.newAction.setText(tr("actionNewScript"))
        self.loadAudioAction.setText(tr("actionLoadAudio"))
        self.saveAction.setText(tr("actionExportResult"))
        self.exitAction.setText(tr("actionExit"))
        self.optionsMenu.setTitle(tr("menuOptions"))
        self.languageMenu.setTitle(tr("menuLanguage"))
        for language, action in self.languageActions.items():
            action.setText(tr(languageTextKeys[language]))
            action.setChecked(language == languageService.currentLanguage())
        self.helpMenu.setTitle(tr("menuHelp"))
        self.themeMenu.setTitle(tr("menuTheme"))
        for theme, action in self.themeActions.items():
            action.setText(tr(themeTextKeys[theme]))
        self.manualAction.setText(tr("actionManual"))
        self.websiteView.retranslate()
        self.aboutAction.setText(tr("actionAbout"))
        self.tabs.setTabText(self.tabs.indexOf(self.voiceTab), tr("tabVoice"))
        self.tabs.setTabText(self.tabs.indexOf(self.generateView), tr("tabGenerate"))
        self.updateGenerateTab()
        self.showDevice()

    def onLanguageChanged(self, _language: str) -> None:
        self.retranslate()
        self.refreshManualLanguage()
        self.showStatus(tr("languageSwitched"))

    def onLanguageChosen(self, language: str) -> None:
        languageService.setLanguage(language)
        # Re-check in case the language was already active and nothing was announced.
        self.languageActions[language].setChecked(True)

    def buildTabs(self) -> None:
        self.tabs = FullWidthTabWidget()
        self.tabs.setObjectName("mainTabs")
        self.tabs.addTab(self.voiceTab, "")
        self.tabs.addTab(self.generateView, "")
        for view in (*self.voiceTab.views(), self.generateView):
            self.connectView(view)
        self.voiceTab.referenceReady.connect(self.generateView.setReference)
        referenceView = self.voiceTab.referenceView
        referenceView.audioFileLoaded.connect(self.onAudioFileLoaded)
        referenceView.recordingChanged.connect(self.onRecordingChanged)
        referenceView.clipAvailabilityChanged.connect(self.onClipAvailabilityChanged)
        self.voiceTab.devicePicker.deviceChanged.connect(self.onDeviceSelected)
        self.generateView.generatingChanged.connect(self.voiceTab.devicePicker.setGenerating)
        self.updateGenerateTab()
        self.setCentralWidget(self.tabs)

    def onClipAvailabilityChanged(self, _available: bool) -> None:
        self.updateGenerateTab()

    def updateGenerateTab(self) -> None:
        """Generate can be opened only while a voice clip is loaded."""
        available = self.voiceTab.referenceView.clip is not None
        index = self.tabs.indexOf(self.generateView)
        if not available and self.tabs.currentIndex() == index:
            self.tabs.setCurrentWidget(self.voiceTab)
        if self.tabs.isTabEnabled(index) != available:
            self.tabs.setTabEnabled(index, available)
        self.tabs.setTabToolTip(index, "" if available else tr("guidanceNoVoice"))

    def openGenerateTab(self) -> bool:
        if self.voiceTab.referenceView.clip is None:
            self.tabs.setCurrentWidget(self.voiceTab)
            self.showStatus(tr("guidanceNoVoice"))
            return False
        self.tabs.setCurrentWidget(self.generateView)
        return True

    def buildDeviceLabel(self) -> None:
        self.deviceLabel = QLabel()
        self.deviceLabel.setObjectName("deviceLabel")
        self.statusBar().addPermanentWidget(self.deviceLabel)

    def startDeviceCheck(self) -> None:
        """Importing torch takes seconds, so the check runs off this thread."""
        self.tasks.start(
            deviceService.detectDevices, self.onDevicesDetected, self.onDeviceCheckFailed
        )

    def onDevicesDetected(self, inventory: object) -> None:
        if not isinstance(inventory, DeviceInventory):
            return
        self.voiceTab.devicePicker.setInventory(inventory)

    def onDeviceSelected(self, device: object) -> None:
        if not isinstance(device, DeviceInfo):
            return
        self.device = device
        self.showDevice()
        self.generateView.setDevice(device)

    def showDevice(self) -> None:
        if self.device is None:
            self.deviceLabel.setText(tr("deviceChecking"))
        else:
            described = deviceService.describeDevice(self.device)
            self.deviceLabel.setText(tr("deviceLabel", device=described))

    def onDeviceCheckFailed(self, message: str) -> None:
        self.onDevicesDetected(DeviceInventory(devices=(DeviceInfo("cpu"),)))
        self.showError(tr("deviceCheckFailedTitle"), tr("deviceCheckFailed", detail=message))

    def restoreWindow(self) -> None:
        """Reopen where the user left it; the defaults above stand on first run."""
        geometry = windowStateService.loadGeometry()
        if geometry is not None:
            self.restoreGeometry(geometry)
        state = windowStateService.loadState()
        if state is not None:
            self.restoreState(state)

    def buildMenuBar(self) -> None:
        # Menus are kept as attributes: features can extend them later, and it
        # prevents the Python wrappers from being garbage-collected.
        fileMenu = self.fileMenu = self.menuBar().addMenu("")

        self.newAction = QAction(self)
        self.newAction.setShortcut(QKeySequence.StandardKey.New)
        self.newAction.triggered.connect(self.onFileNew)
        fileMenu.addAction(self.newAction)

        self.loadAudioAction = QAction(self)
        self.loadAudioAction.setShortcut(QKeySequence.StandardKey.Open)
        self.loadAudioAction.triggered.connect(self.onLoadAudioFile)
        fileMenu.addAction(self.loadAudioAction)

        self.saveAction = QAction(self)
        self.saveAction.setShortcut(QKeySequence.StandardKey.Save)
        self.saveAction.triggered.connect(self.onFileSave)
        fileMenu.addAction(self.saveAction)

        fileMenu.addSeparator()

        self.exitAction = QAction(self)
        self.exitAction.setShortcut(QKeySequence("Ctrl+Q"))
        self.exitAction.triggered.connect(self.close)
        fileMenu.addAction(self.exitAction)

        self.buildOptionsMenu()

        helpMenu = self.helpMenu = self.menuBar().addMenu("")

        self.themeMenu = helpMenu.addMenu("")
        self.themeGroup = QActionGroup(self)
        self.themeGroup.setExclusive(True)
        self.themeActions: dict[str, QAction] = {}
        activeTheme = themeService.loadTheme()
        for theme in themeService.themeChoices:
            action = QAction(self)
            action.setCheckable(True)
            action.setChecked(theme == activeTheme)
            action.triggered.connect(partial(self.onThemeChosen, theme))
            self.themeGroup.addAction(action)
            self.themeMenu.addAction(action)
            self.themeActions[theme] = action

        helpMenu.addSeparator()

        self.manualAction = QAction(self)
        self.manualAction.setShortcut(QKeySequence.StandardKey.HelpContents)  # F1
        self.manualAction.triggered.connect(self.onHelpManual)
        helpMenu.addAction(self.manualAction)

        self.websiteView = WebsiteView(self)
        self.websiteAction = self.websiteView.websiteAction
        self.connectView(self.websiteView)
        helpMenu.addAction(self.websiteAction)

        self.aboutAction = QAction(self)
        self.aboutAction.triggered.connect(self.onHelpAbout)
        helpMenu.addAction(self.aboutAction)

    def buildOptionsMenu(self) -> None:
        """Options > Language: English or French, for the interface and the voice."""
        self.optionsMenu = self.menuBar().addMenu("")
        self.languageMenu = self.optionsMenu.addMenu("")
        self.languageGroup = QActionGroup(self)
        self.languageGroup.setExclusive(True)
        self.languageActions: dict[str, QAction] = {}
        for language in languageService.languageChoices:
            action = QAction(self)
            action.setCheckable(True)
            action.triggered.connect(partial(self.onLanguageChosen, language))
            self.languageGroup.addAction(action)
            self.languageMenu.addAction(action)
            self.languageActions[language] = action

    def connectView(self, view: ReportingView) -> None:
        """Wire a view's status and failures into this window.

        Call this for every view you add. Status goes to the bar, failures go
        to a dialog, and the view is spared knowing which is which.
        """
        view.statusMessage.connect(self.showStatus)
        view.errorMessage.connect(self.showError)

    def showStatus(self, message: str) -> None:
        self.statusBar().showMessage(message)

    def showError(self, title: str, message: str) -> None:
        """Kept a method so tests can watch for it without a dialog opening."""
        showError(self, title, message)

    def onThemeChosen(self, theme: str) -> None:
        themeService.saveTheme(theme)
        themeService.applyTheme(theme)
        if theme == themeService.systemTheme:
            self.showStatus(tr("themeFollowsSystem"))
        elif theme == themeService.darkTheme:
            self.showStatus(tr("themeAppliedDark"))
        else:
            self.showStatus(tr("themeAppliedLight"))

    def onFileNew(self) -> None:
        if self.openGenerateTab():
            self.generateView.clearScript()

    def onLoadAudioFile(self) -> None:
        self.voiceTab.referenceView.loadAudioFile()

    def onAudioFileLoaded(self, _name: str) -> None:
        # Loaded from the Generate tab too; show where the clip now is.
        self.tabs.setCurrentWidget(self.voiceTab)

    def onRecordingChanged(self, recording: bool) -> None:
        self.loadAudioAction.setEnabled(not recording)

    def onFileSave(self) -> None:
        if self.openGenerateTab():
            self.generateView.onExportClicked()

    def onHelpManual(self) -> None:
        """Open the manual, preferring the published copy when there is one.

        Whether it is reachable has to be asked separately: openUrl reports
        that a browser launched, not that the page loaded. The ask can hang
        until its timeout, so it happens off this thread. With manualUrl empty
        - which is how a new app starts - the service answers no immediately
        and the local copy is used without touching the network.
        """
        if self.manualWorker is not None:
            return
        self.manualAction.setEnabled(False)
        self.showStatus(tr("manualLooking"))
        worker = ManualWorker(parent=self)
        worker.resolved.connect(self.openManual)
        worker.finished.connect(self.onManualCheckFinished)
        self.manualWorker = worker
        worker.start()

    def openManual(self, publishedIsReachable: bool) -> None:
        if publishedIsReachable and QDesktopServices.openUrl(
            QUrl(appConfig.manualUrl)
        ):
            self.showStatus(tr("manualOpeningBrowser"))
            return
        if self.showLocalManual():
            return
        # Leaving the reader with nothing is worse than making them copy a path.
        local = appConfig.localManualPath(languageService.currentLanguage())
        QMessageBox.information(
            self,
            tr("manualTitle"),
            tr("manualMissing", url=appConfig.manualUrl or tr("manualNothingPublished"),
               path=local),
        )

    def showLocalManual(self) -> bool:
        """The copy on this disk, in the interface language, shown by the app.

        Shown by the app rather than handed to Windows: the program .md files
        open with may show the raw markup. False if it cannot be read.
        One window is kept; asking again reloads it and brings it forward.
        """
        local = appConfig.localManualPath(languageService.currentLanguage())
        try:
            if self.manualViewer is None:
                self.manualViewer = ManualViewer(local, self)
                # F1 there too: a window of its own, it would not hear this one's.
                self.manualViewer.addAction(self.manualAction)
            else:
                self.manualViewer.showManual(local)  # the copy or language may have changed
                self.manualViewer.load()
        except OSError:
            return False
        self.manualViewer.showSection("")
        self.showStatus(tr("manualOpenInWindow"))
        return True

    def refreshManualLanguage(self) -> None:
        """An open manual follows Options > Language, text and labels alike."""
        if self.manualViewer is None or not self.manualViewer.isVisible():
            return
        try:
            self.manualViewer.showManual(
                appConfig.localManualPath(languageService.currentLanguage()))
        except OSError:
            # The manual in the previous language stays on screen.
            local = appConfig.localManualPath(languageService.currentLanguage())
            self.showError(
                tr("manualTitle"),
                tr("manualMissing", url=appConfig.manualUrl or tr("manualNothingPublished"),
                   path=local),
            )

    def onManualCheckFinished(self) -> None:
        if self.manualWorker is not None:
            self.manualWorker.deleteLater()
            self.manualWorker = None
        self.manualAction.setEnabled(True)

    def closeEvent(self, event: QCloseEvent) -> None:
        if self.manualWorker is not None:
            # Short, but a thread running into interpreter shutdown turns a
            # clean exit into a crash.
            self.manualWorker.wait(int(appConfig.manualTimeoutSeconds * 1000) + 1000)
        # A generation in progress stops after its current sentence.
        self.voiceTab.shutdown()
        self.generateView.shutdown()
        self.tasks.waitForAll()
        windowStateService.saveWindow(self.saveGeometry(), self.saveState())
        super().closeEvent(event)

    def onHelpAbout(self) -> None:
        if showAbout(self):
            self.showStatus(tr("donationOpening"))

