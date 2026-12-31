"""Smoke tests for the main window."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence

from voiceCloningStudio import appConfig
from voiceCloningStudio.services import languageService, themeService
from voiceCloningStudio.ui.mainWindow import MainWindow


def testMainWindowOpens(qtbot) -> None:
    mainWindow = MainWindow()
    qtbot.addWidget(mainWindow)
    mainWindow.show()

    assert mainWindow.isVisible()
    assert mainWindow.windowTitle() == "Voice Cloning Studio"
    assert mainWindow.statusBar().currentMessage() == "Ready"


def testVoiceAndGenerateTabs(qtbot) -> None:
    mainWindow = MainWindow()
    qtbot.addWidget(mainWindow)

    tabs = mainWindow.tabs
    assert [tabs.tabText(i) for i in range(tabs.count())] == ["Voice", "Generate"]
    assert tabs.widget(0) is mainWindow.voiceTab
    assert tabs.widget(1) is mainWindow.generateView


def testDeviceIsShownOnTheStatusBar(qtbot) -> None:
    mainWindow = MainWindow()
    qtbot.addWidget(mainWindow)

    qtbot.waitUntil(lambda: mainWindow.generateView.device is not None, timeout=5000)
    assert mainWindow.deviceLabel.text() == "Device: CPU (Test)"


def testAChosenReferenceReachesTheGenerateTab(qtbot, referenceWav) -> None:
    mainWindow = MainWindow()
    qtbot.addWidget(mainWindow)

    mainWindow.voiceTab.referenceReady.emit(referenceWav, "Anna")

    assert mainWindow.generateView.referencePath == referenceWav
    assert "Anna" in mainWindow.generateView.voiceLabel.text()


def testViewFailuresGoToADialog(qtbot, monkeypatch) -> None:
    mainWindow = MainWindow()
    qtbot.addWidget(mainWindow)
    shown: list[tuple[str, str]] = []
    monkeypatch.setattr(mainWindow, "showError", lambda title, text: shown.append((title, text)))
    # connectView bound the original method, so reconnect to the patched one.
    mainWindow.generateView.errorMessage.disconnect()
    mainWindow.generateView.errorMessage.connect(mainWindow.showError)

    mainWindow.generateView.reportError("Generation Failed", "Out of memory.")

    assert shown == [("Generation Failed", "Out of memory.")]


def testMenuBarStructure(qtbot) -> None:
    mainWindow = MainWindow()
    qtbot.addWidget(mainWindow)

    menuTitles = [action.text() for action in mainWindow.menuBar().actions()]
    assert menuTitles == ["&File", "&Options", "&Help"]

    fileItems = [a.text() for a in mainWindow.fileMenu.actions() if not a.isSeparator()]
    assert fileItems == [
        "&New Script", "&Load Audio File...", "&Export Result...", "E&xit"
    ]
    assert any(a.isSeparator() for a in mainWindow.fileMenu.actions())

    helpItems = [a.text() for a in mainWindow.helpMenu.actions() if not a.isSeparator()]
    assert helpItems == ["&Theme", "User &Manual...", "App &Website", "&About"]

    assert [a.text() for a in mainWindow.optionsMenu.actions()] == ["&Language"]


def testLanguageMenuOffersEnglishAndFrench(qtbot) -> None:
    mainWindow = MainWindow()
    qtbot.addWidget(mainWindow)

    actions = mainWindow.languageMenu.actions()
    assert [a.text() for a in actions] == ["&English", "&Français"]
    assert all(a.isCheckable() for a in actions)
    assert mainWindow.languageGroup.isExclusive()
    assert mainWindow.languageActions[languageService.english].isChecked()


def testChoosingFrenchRetranslatesTheWholeWindow(qtbot) -> None:
    mainWindow = MainWindow()
    qtbot.addWidget(mainWindow)
    qtbot.waitUntil(lambda: mainWindow.generateView.device is not None, timeout=5000)

    mainWindow.languageActions[languageService.french].trigger()

    assert languageService.currentLanguage() == languageService.french
    assert mainWindow.languageActions[languageService.french].isChecked()
    assert [a.text() for a in mainWindow.menuBar().actions()] == ["&Fichier", "&Options", "&Aide"]
    assert mainWindow.languageMenu.title() == "&Langue"
    assert mainWindow.newAction.text() == "&Nouveau texte"
    assert mainWindow.themeActions[themeService.darkTheme].text() == "&Sombre"
    tabs = mainWindow.tabs
    assert [tabs.tabText(i) for i in range(tabs.count())] == ["Voix", "Générer"]
    assert mainWindow.deviceLabel.text() == "Processeur : CPU (Test)"
    reference = mainWindow.voiceTab.referenceView
    assert mainWindow.loadAudioAction.text() == "&Charger un fichier audio..."
    assert not hasattr(reference, "loadButton")
    assert reference.recordButton.text() == "Enregistrer"
    assert mainWindow.voiceTab.profilesView.deleteButton.text() == "Supprimer"
    assert "français" in mainWindow.statusBar().currentMessage()

    mainWindow.languageActions[languageService.english].trigger()
    assert mainWindow.newAction.text() == "&New Script"
    assert [tabs.tabText(i) for i in range(tabs.count())] == ["Voice", "Generate"]


def testTheLanguageChoiceIsRememberedAndRestored(qtbot) -> None:
    first = MainWindow()
    qtbot.addWidget(first)
    first.languageActions[languageService.french].trigger()

    assert languageService.loadLanguage() == languageService.french
    # A new launch: main.py applies the saved choice before building the window.
    languageService.setLanguage(languageService.english, persist=False)
    languageService.setLanguage(languageService.loadLanguage(), persist=False)
    reopened = MainWindow()
    qtbot.addWidget(reopened)

    assert reopened.languageActions[languageService.french].isChecked()
    assert reopened.fileMenu.title() == "&Fichier"


def testThemeMenuOffersSystemLightDark(qtbot) -> None:
    mainWindow = MainWindow()
    qtbot.addWidget(mainWindow)

    labels = [a.text() for a in mainWindow.themeMenu.actions()]
    assert labels == ["Use &System Theme", "&Light", "&Dark"]
    assert all(a.isCheckable() for a in mainWindow.themeMenu.actions())
    assert mainWindow.themeGroup.isExclusive()
    # Following Windows is the default.
    assert mainWindow.themeActions[themeService.systemTheme].isChecked()


def testChoosingDarkAppliesAndRemembersIt(qtbot, observableColorScheme) -> None:
    mainWindow = MainWindow()
    qtbot.addWidget(mainWindow)

    mainWindow.themeActions[themeService.darkTheme].trigger()

    # The window's own job: remember the choice and say so.
    assert themeService.loadTheme() == themeService.darkTheme
    assert "Dark theme applied" in mainWindow.statusBar().currentMessage()
    # Whether Qt then paints dark is only observable on some platforms.
    if observableColorScheme:
        assert themeService.currentColorScheme() == Qt.ColorScheme.Dark


def testSavedThemeIsRestoredOnNextLaunch(qtbot) -> None:
    first = MainWindow()
    qtbot.addWidget(first)
    first.themeActions[themeService.lightTheme].trigger()

    reopened = MainWindow()
    qtbot.addWidget(reopened)

    assert reopened.themeActions[themeService.lightTheme].isChecked()


def testFirstRunUsesTheDefaultSize(qtbot) -> None:
    mainWindow = MainWindow()
    qtbot.addWidget(mainWindow)

    assert mainWindow.size().width() == appConfig.defaultWindowWidth
    assert mainWindow.size().height() == appConfig.defaultWindowHeight


def testPositionAndSizeAreRestoredOnNextLaunch(qtbot) -> None:
    first = MainWindow()
    qtbot.addWidget(first)
    first.show()
    qtbot.waitExposed(first)
    first.setGeometry(80, 60, 760, 560)
    qtbot.wait(50)
    expected = first.geometry()
    expectedPos = first.pos()
    first.close()

    reopened = MainWindow()
    qtbot.addWidget(reopened)
    reopened.show()
    qtbot.waitExposed(reopened)

    assert reopened.size() == expected.size()
    assert reopened.pos() == expectedPos


def testFileMenuDrivesTheVoiceFeatures(qtbot, monkeypatch, referenceWav, toneClip) -> None:
    mainWindow = MainWindow()
    qtbot.addWidget(mainWindow)
    mainWindow.voiceTab.referenceView.setClip(toneClip(8.0), "reference.wav", referenceWav)
    asked: list[str] = []
    monkeypatch.setattr(
        mainWindow.voiceTab.referenceView, "askOpenPath", lambda: asked.append("open")
    )

    mainWindow.generateView.scriptEdit.setPlainText("Some text.")
    mainWindow.newAction.trigger()
    assert mainWindow.generateView.scriptEdit.toPlainText() == ""
    assert mainWindow.statusBar().currentMessage() == "Script cleared."

    mainWindow.loadAudioAction.trigger()
    assert asked == ["open"]
    assert mainWindow.loadAudioAction.shortcut() == QKeySequence(QKeySequence.StandardKey.Open)

    mainWindow.saveAction.trigger()
    assert "Generate speech first" in mainWindow.statusBar().currentMessage()


def testAboutOpensTheDialogAndReportsADonation(qtbot, monkeypatch) -> None:
    """The About text itself is covered in testAboutDialog."""
    mainWindow = MainWindow()
    qtbot.addWidget(mainWindow)
    monkeypatch.setattr(
        "voiceCloningStudio.ui.mainWindow.showAbout", lambda parent: True
    )

    mainWindow.onHelpAbout()

    assert "donation page" in mainWindow.statusBar().currentMessage()


def openedUrls(monkeypatch) -> list[str]:
    """Collect what the app asked the desktop to open, and say it worked."""
    opened: list[str] = []
    monkeypatch.setattr(
        "voiceCloningStudio.ui.mainWindow.QDesktopServices.openUrl",
        lambda url: opened.append(url.toString()) or True,
    )
    return opened


def testManualHasTheStandardHelpShortcut(qtbot) -> None:
    mainWindow = MainWindow()
    qtbot.addWidget(mainWindow)

    assert mainWindow.manualAction.shortcut() == QKeySequence.StandardKey.HelpContents


def testTheStubManualShipsWithTheTemplate() -> None:
    """Without it the menu item would fail the first time anybody clicked it."""
    assert appConfig.manualPath.exists()
    assert appConfig.manualPath.read_text(encoding="utf-8").strip()


def testNothingIsPublishedUntilTheAuthorSaysSo() -> None:
    """A new app has no manual online, so the default must not pretend it has."""
    assert appConfig.manualUrl == ""


def testTheLocalCopyIsShownByTheAppWhenNothingIsPublished(qtbot, monkeypatch) -> None:
    """In the app's own manual window, not handed to another program."""
    mainWindow = MainWindow()
    qtbot.addWidget(mainWindow)
    opened = openedUrls(monkeypatch)

    mainWindow.openManual(publishedIsReachable=False)

    assert opened == []
    assert mainWindow.manualViewer is not None
    assert mainWindow.manualViewer.isVisible()
    assert "own window" in mainWindow.statusBar().currentMessage()
    mainWindow.manualViewer.close()


def testThePublishedCopyWinsWhenItAnswers(qtbot, monkeypatch) -> None:
    """Set manualUrl and the behaviour switches, with no other change."""
    monkeypatch.setattr(appConfig, "manualUrl", "https://example.invalid/manual")
    mainWindow = MainWindow()
    qtbot.addWidget(mainWindow)
    opened = openedUrls(monkeypatch)

    mainWindow.openManual(publishedIsReachable=True)

    assert opened == ["https://example.invalid/manual"]
    assert "browser" in mainWindow.statusBar().currentMessage()


def testAMissingManualLeavesTheReaderAnAddress(qtbot, monkeypatch, tmp_path) -> None:
    """Nothing opened, so the path has to be readable somewhere."""
    monkeypatch.setattr(appConfig, "manualPath", tmp_path / "gone.md")
    mainWindow = MainWindow()
    qtbot.addWidget(mainWindow)
    openedUrls(monkeypatch)
    shown: list[str] = []
    monkeypatch.setattr(
        "voiceCloningStudio.ui.mainWindow.QMessageBox.information",
        lambda parent, title, text: shown.append(text),
    )

    mainWindow.openManual(publishedIsReachable=False)

    assert shown and "gone.md" in shown[0]
    assert "nothing published" in shown[0]


def testTheCheckRunsOffTheInterfaceThread(qtbot, monkeypatch) -> None:
    """A network probe can hang until its timeout; the window must not."""
    mainWindow = MainWindow()
    qtbot.addWidget(mainWindow)
    openedUrls(monkeypatch)

    with qtbot.waitSignal(mainWindow.manualAction.changed, timeout=5000):
        mainWindow.onHelpManual()
    # Disabled while the probe is in flight, so it cannot be started twice.
    assert not mainWindow.manualAction.isEnabled()

    assert mainWindow.manualWorker is not None
    mainWindow.manualWorker.wait(5000)
    qtbot.waitUntil(lambda: mainWindow.manualWorker is None, timeout=5000)
    assert mainWindow.manualAction.isEnabled()



def testLoadAudioFileFromTheMenuShowsTheClipOnTheVoiceTab(
    qtbot, monkeypatch, referenceWav, toneClip
) -> None:
    mainWindow = MainWindow()
    qtbot.addWidget(mainWindow)
    reference = mainWindow.voiceTab.referenceView
    reference.setClip(toneClip(8.0), "before.wav", referenceWav)
    monkeypatch.setattr(reference, "askOpenPath", lambda: referenceWav)
    mainWindow.tabs.setCurrentWidget(mainWindow.generateView)

    with qtbot.waitSignal(reference.referenceReady, timeout=5000):
        mainWindow.loadAudioAction.trigger()

    assert mainWindow.tabs.currentWidget() is mainWindow.voiceTab
    assert "reference.wav" in reference.clipInfoLabel.text()
    assert mainWindow.generateView.voiceLabel.text() == "Voice: reference.wav"


def testCancellingTheFileDialogStaysOnTheTab(qtbot, monkeypatch, referenceWav, toneClip) -> None:
    mainWindow = MainWindow()
    qtbot.addWidget(mainWindow)
    mainWindow.voiceTab.referenceView.setClip(toneClip(8.0), "reference.wav", referenceWav)
    monkeypatch.setattr(mainWindow.voiceTab.referenceView, "askOpenPath", lambda: None)
    mainWindow.tabs.setCurrentWidget(mainWindow.generateView)

    mainWindow.loadAudioAction.trigger()

    assert mainWindow.tabs.currentWidget() is mainWindow.generateView


def testLoadAudioFileWaitsWhileRecording(qtbot) -> None:
    mainWindow = MainWindow()
    qtbot.addWidget(mainWindow)
    reference = mainWindow.voiceTab.referenceView

    reference.recordingChanged.emit(True)
    assert not mainWindow.loadAudioAction.isEnabled()
    reference.recordingChanged.emit(False)
    assert mainWindow.loadAudioAction.isEnabled()
