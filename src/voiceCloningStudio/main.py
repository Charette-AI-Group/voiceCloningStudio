"""Application entry point — wiring only."""

from __future__ import annotations

import ctypes
import logging
import sys

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from voiceCloningStudio import appConfig
from voiceCloningStudio.services import languageService, loggingService, themeService
from voiceCloningStudio.ui.mainWindow import MainWindow

logger = logging.getLogger(__name__)


def setWindowsAppUserModelId() -> None:
    """Give the app its own Windows taskbar identity so Windows shows its icon, not Python's."""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            appConfig.windowsAppUserModelId
        )
    except (AttributeError, OSError) as error:
        logger.debug("Could not set Windows AppUserModelID: %s", error)


def main() -> int:
    loggingService.configureLogging()
    # Before the application and its window exist, or the taskbar keeps Python's icon.
    setWindowsAppUserModelId()
    app = QApplication(sys.argv)
    app.setApplicationName(appConfig.appName)
    app.setApplicationVersion(appConfig.appVersion)
    app.setOrganizationName(appConfig.organizationName)
    if appConfig.iconFile.exists():
        app.setWindowIcon(QIcon(str(appConfig.iconFile)))
    # Follows Windows unless the user picked an override under Help > Theme.
    themeService.applyTheme(themeService.loadTheme())
    # English or French, as chosen last time (Options > Language).
    languageService.setLanguage(languageService.loadLanguage(), persist=False)

    mainWindow = MainWindow()
    mainWindow.show()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
