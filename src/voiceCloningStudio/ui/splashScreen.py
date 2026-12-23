"""The splash screen, shown while the main window is imported and built.

A fresh start of the app can be slow: Python and Qt load from disk, then the
main window brings in the audio libraries (numpy and soundfile). Qt itself is
ready well before that, so the splash goes up first and the window is imported
afterwards. Importing the main window at module scope would spend that wait
before `main` runs, and leave nothing to show it with.

The splash is a frameless window of our own rather than Qt's QSplashScreen,
as in the 26netScope app, where it was chosen because QSplashScreen was slow
to appear.

Set the environment variable named by `appConfig.noSplashEnvVar` to 1 to
skip it, for screenshot tooling or anyone who finds it irritating.
"""

from __future__ import annotations

import os

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QIcon, QLinearGradient, QPainter, QPaintEvent, QPixmap
from PySide6.QtWidgets import QApplication, QWidget

from voiceCloningStudio import appConfig
from voiceCloningStudio.services.languageService import tr

# The icon's badge (tools/makeIcon.py): rose at the top, orange at the bottom.
backgroundTop = QColor("#9F1239")
backgroundBottom = QColor("#EA580C")
titleColour = QColor("#FFFFFF")
# White on the orange near the bottom is weak, so small text is white too and
# gets a soft dark shadow to stay easy to read.
subtleColour = QColor("#FFFFFF")
shadowColour = QColor(60, 5, 20, 150)

splashWidth, splashHeight = 680, 240
artworkSize = 112
cornerRadius = 16
textLeft = 28 + artworkSize + 24


def splashDisabled() -> bool:
    return os.environ.get(appConfig.noSplashEnvVar, "") == "1"


def titleFont() -> QFont:
    font = QFont()
    font.setPointSize(22)
    font.setWeight(QFont.Weight.Bold)
    return font


def drawText(painter: QPainter, x: int, y: int, text: str, colour: QColor) -> None:
    """Text with a soft shadow just below and to the right of it."""
    painter.setPen(shadowColour)
    painter.drawText(x + 1, y + 2, text)
    painter.setPen(colour)
    painter.drawText(x, y, text)


def artwork() -> QPixmap:
    """Drawn rather than loaded, so it needs no file beyond the icon."""
    pixmap = QPixmap(splashWidth, splashHeight)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    background = QLinearGradient(0, 0, 0, splashHeight)
    background.setColorAt(0.0, backgroundTop)
    background.setColorAt(1.0, backgroundBottom)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(background)
    painter.drawRoundedRect(0, 0, splashWidth, splashHeight, cornerRadius, cornerRadius)

    if appConfig.iconFile.is_file():
        # QIcon, not QPixmap: a .ico holds several sizes and QPixmap picks a
        # small one, which then has to be scaled *up*.
        icon = QIcon(str(appConfig.iconFile)).pixmap(artworkSize, artworkSize)
        if not icon.isNull():
            painter.drawPixmap(28, (splashHeight - icon.height()) // 2 - 8, icon)

    painter.setFont(titleFont())
    drawText(painter, textLeft, 108, appConfig.appName, titleColour)

    font = QFont()
    font.setPointSize(9)
    painter.setFont(font)
    drawText(painter, textLeft, 142, tr("aboutVersion", version=appConfig.appVersion), subtleColour)
    drawText(painter, textLeft, 160, appConfig.copyrightHolder, subtleColour)
    painter.end()
    return pixmap


class SplashWindow(QWidget):
    """The artwork, centred on screen, with a line of progress along the bottom."""

    def __init__(self) -> None:
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            # Not decoration alone: this flag is also what makes the window
            # cheap to put up, and keeps it off the taskbar.
            | Qt.WindowType.SplashScreen,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setObjectName("splashWindow")
        self.setWindowTitle(appConfig.appName)
        self.pixmap = artwork()
        self.message = ""
        self.resize(splashWidth, splashHeight)
        self.centreOnScreen()

    def centreOnScreen(self) -> None:
        screen = QApplication.primaryScreen()
        if screen is not None:
            self.move(screen.availableGeometry().center() - self.rect().center())

    def showMessage(self, message: str) -> None:
        self.message = message
        self.update()

    def paintEvent(self, _event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.drawPixmap(0, 0, self.pixmap)
        if self.message:
            font = painter.font()
            font.setPointSize(9)
            painter.setFont(font)
            drawText(painter, 28, splashHeight - 22, self.message, subtleColour)
        painter.end()


def makeSplash() -> SplashWindow | None:
    """The splash, already shown, or None if it is switched off."""
    if splashDisabled():
        return None
    splash = SplashWindow()
    splash.show()
    QApplication.processEvents()  # painted now, not after the imports that follow
    return splash


def report(splash: SplashWindow | None, message: str) -> None:
    """Say what is happening, and let Qt actually paint it."""
    if splash is None:
        return
    splash.showMessage(message)
    QApplication.processEvents()


def finish(splash: SplashWindow | None, window: QWidget | None) -> None:
    """Take the splash down as the window appears, not a moment before."""
    if splash is not None:
        splash.close()
        splash.deleteLater()
        if window is not None:
            window.raise_()
            window.activateWindow()
