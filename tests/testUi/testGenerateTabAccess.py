"""The Generate tab opens only when a voice clip is loaded."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QHelpEvent, QKeySequence, QPalette
from PySide6.QtWidgets import QApplication, QToolTip

from voiceCloningStudio.services import languageService, themeService
from voiceCloningStudio.services.languageService import tr
from voiceCloningStudio.services.voiceCloning.inputLevelService import PeakTracker
from voiceCloningStudio.ui.mainWindow import MainWindow
from voiceCloningStudio.ui.widgets import tabStyling


class FakeRecorder:
    def __init__(self, clip) -> None:
        self.clip = clip
        self.isRecording = False
        self.elapsedSeconds = 0.0
        self.gain = 1.0
        self.level = PeakTracker()

    def start(self, microphone=None) -> None:
        self.isRecording = True

    def stop(self):
        self.isRecording = False
        return self.clip


@pytest.fixture
def window(qtbot, toneClip):
    main = MainWindow()
    qtbot.addWidget(main)
    main.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    main.voiceTab.referenceView.recorder = FakeRecorder(toneClip(8.0))
    main.resize(992, 662)
    main.show()
    main.activateWindow()
    qtbot.wait(50)
    yield main
    main.close()


def generateEnabled(window: MainWindow) -> bool:
    return window.tabs.isTabEnabled(window.tabs.indexOf(window.generateView))


def assertLocked(window: MainWindow) -> None:
    assert not generateEnabled(window)
    assert not window.generateView.isEnabled()
    assert window.tabs.currentWidget() is window.voiceTab


def testGenerateStartsDisabledAndEnablesForALoadedFile(window, qtbot, monkeypatch, referenceWav):
    assertLocked(window)
    ref = window.voiceTab.referenceView
    monkeypatch.setattr(ref, "askOpenPath", lambda: referenceWav)
    window.loadAudioAction.trigger()
    qtbot.waitUntil(lambda: generateEnabled(window), timeout=5000)
    assert ref.clipInfoLabel.text() == "reference.wav - 0:08"
    assert window.tabs.tabToolTip(1) == ""
    window.tabs.setCurrentWidget(window.generateView)
    assert window.tabs.currentWidget() is window.generateView


def testGenerateEnablesAfterARecording(window) -> None:
    ref = window.voiceTab.referenceView
    ref.recordButton.click()
    assertLocked(window)
    ref.recordButton.click()
    assert ref.clip is not None
    assert generateEnabled(window)


def testSavedVoiceEnablesGenerateAndDeletingItReturnsToVoice(window, qtbot, monkeypatch, toneClip):
    profiles = window.voiceTab.profilesView
    profiles.service.saveProfile("Bella", toneClip(8.0))
    profiles.refreshProfiles()
    profiles.profileList.setCurrentRow(0)
    assertLocked(window)  # Selecting a row does not load the voice.

    profiles.useButton.click()
    qtbot.waitUntil(lambda: generateEnabled(window), timeout=5000)
    qtbot.waitUntil(lambda: window.voiceTab.referenceView.referencePath is not None, timeout=5000)
    window.tabs.setCurrentWidget(window.generateView)
    window.generateView.scriptEdit.setPlainText("Keep this text.")

    monkeypatch.setattr(profiles, "confirmDelete", lambda profile: True)
    profiles.deleteButton.click()
    assertLocked(window)
    assert window.generateView.scriptEdit.toPlainText() == "Keep this text."

    ref = window.voiceTab.referenceView
    ref.setClip(toneClip(6.0), "Another", None)
    assert generateEnabled(window)
    window.tabs.setCurrentWidget(window.generateView)
    assert window.generateView.scriptEdit.toPlainText() == "Keep this text."


def testNoRouteOpensGenerateWithoutAClip(window, qtbot) -> None:
    window.generateView.scriptEdit.setPlainText("Keep this text.")
    bar = window.tabs.tabBar()
    qtbot.mouseClick(bar, Qt.MouseButton.LeftButton, pos=bar.tabRect(1).center())
    assertLocked(window)

    bar.setFocus()
    for key in (Qt.Key.Key_Right, Qt.Key.Key_Left, Qt.Key.Key_End):
        qtbot.keyClick(bar, key)
        assertLocked(window)
    for key, modifiers in (
        (Qt.Key.Key_Tab, Qt.KeyboardModifier.ControlModifier),
        (Qt.Key.Key_PageDown, Qt.KeyboardModifier.ControlModifier),
        (Qt.Key.Key_PageUp, Qt.KeyboardModifier.ControlModifier),
    ):
        qtbot.keyClick(window, key, modifiers)
        assertLocked(window)

    window.tabs.setCurrentIndex(1)
    assertLocked(window)
    window.tabs.setCurrentWidget(window.generateView)
    assertLocked(window)

    for action in (window.newAction, window.saveAction):
        window.statusBar().clearMessage()
        shortcut = action.shortcut()
        assert not shortcut.isEmpty()
        qtbot.keySequence(window, QKeySequence(shortcut))
        qtbot.wait(20)
        assertLocked(window)
        assert window.statusBar().currentMessage() == tr("guidanceNoVoice")
        action.trigger()
        assertLocked(window)
    assert window.generateView.scriptEdit.toPlainText() == "Keep this text."


def testDisabledGenerateExplainsWhyInBothLanguages(window, qtbot) -> None:
    bar = window.tabs.tabBar()
    for language in ("en", "fr"):
        languageService.setLanguage(language, persist=False)
        assert window.tabs.tabToolTip(1) == tr("guidanceNoVoice")
        pos = bar.tabRect(1).center()
        event = QHelpEvent(QEvent.Type.ToolTip, pos, bar.mapToGlobal(pos))
        QApplication.sendEvent(bar, event)
        qtbot.wait(20)
        assert QToolTip.text() == tr("guidanceNoVoice")
    QToolTip.hideText()


@pytest.mark.parametrize("theme", ["light", "dark"])
def testDisabledGenerateLooksDifferent(window, qtbot, qapp, theme, toneClip) -> None:
    themeService.applyTheme(theme)
    qtbot.wait(100)
    bar = window.tabs.tabBar()

    def colours() -> set[str]:
        image = bar.grab().toImage()
        ratio = image.devicePixelRatio()
        rect = bar.tabRect(1)
        found = set()
        for y in range(int((rect.top() + 6) * ratio), int((rect.bottom() - 3) * ratio)):
            for x in range(int((rect.center().x() - 60) * ratio),
                           int((rect.center().x() + 60) * ratio)):
                found.add(image.pixelColor(x, y).name())
        return found

    palette = qapp.palette()
    page = palette.color(QPalette.ColorRole.Window)
    ink = palette.color(QPalette.ColorRole.WindowText)
    faded = tabStyling.blend(page, ink, tabStyling.disabledInk)
    disabledColours = colours()
    assert ink.name() not in disabledColours

    window.voiceTab.referenceView.setClip(toneClip(8.0), "Clip", None)
    qtbot.wait(50)
    enabledColours = colours()
    assert disabledColours != enabledColours
    assert f"color: {faded.name()}" in window.tabs.styleSheet()
