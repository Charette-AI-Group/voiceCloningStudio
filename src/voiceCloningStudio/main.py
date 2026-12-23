"""Application entry point — wiring only.

The order here is deliberate. Qt is ready quickly, while importing the main
window (the audio libraries numpy and soundfile, and the views) takes longer,
especially from a cold disk. So the splash goes up first and the window is
imported afterwards: importing it at module scope would spend that wait
before `main` runs, and leave nothing to put on screen.
"""

from __future__ import annotations

import ctypes
import logging
import sys

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from voiceCloningStudio import appConfig
from voiceCloningStudio.services import languageService, loggingService, themeService
from voiceCloningStudio.services.voiceCloning import modelCacheService
from voiceCloningStudio.ui import splashScreen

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
    # Before the window imports torch, TTS, or huggingface_hub: models live in Documents.
    modelCacheService.useModelCache()
    loggingService.configureLogging()
    from voiceCloningStudio.services.voiceCloning import studioFoldersService

    try:
        studioFoldersService.prepareStudioFolders()
    except OSError:
        logger.exception("Could not prepare the folders in Documents")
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
    # English or French, as chosen last time (Options > Language). Set before
    # the splash, so its status text is in that language.
    languageService.setLanguage(languageService.loadLanguage(), persist=False)

    # Up now, while Qt is the only thing loaded, and covering the import
    # below - which is where the wait is.
    splash = splashScreen.makeSplash()
    splashScreen.report(splash, languageService.tr("splashLoading"))

    from voiceCloningStudio.ui.mainWindow import MainWindow

    splashScreen.report(splash, languageService.tr("splashBuilding"))
    mainWindow = MainWindow()
    mainWindow.show()
    splashScreen.finish(splash, mainWindow)

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
