"""Application entry point — wiring only."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from voiceCloningStudio import appConfig
from voiceCloningStudio.services import languageService, loggingService, themeService
from voiceCloningStudio.ui.mainWindow import MainWindow


def main() -> int:
    loggingService.configureLogging()
    app = QApplication(sys.argv)
    app.setApplicationName(appConfig.appName)
    app.setApplicationVersion(appConfig.appVersion)
    app.setOrganizationName(appConfig.organizationName)
    # Follows Windows unless the user picked an override under Help > Theme.
    themeService.applyTheme(themeService.loadTheme())
    # English or French, as chosen last time (Options > Language).
    languageService.setLanguage(languageService.loadLanguage(), persist=False)

    mainWindow = MainWindow()
    mainWindow.show()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())

