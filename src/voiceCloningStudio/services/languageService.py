"""The interface language (English or French), shared by the whole app.

The choice also decides the language XTTS speaks and how scripts are split
into sentences. Views connect to notifier.languageChanged and re-read their
text with tr(); messages made before a switch keep the language they were made
in. Qt's own standard texts (OK, Cancel, Yes, No) follow through Qt's bundled
qtbase translation.
"""

from __future__ import annotations

import logging

from PySide6.QtCore import QCoreApplication, QLibraryInfo, QLocale, QObject, QTranslator, Signal

from voiceCloningStudio.services import settingsService
from voiceCloningStudio.services.stringTable import strings

logger = logging.getLogger(__name__)

english = "en"
french = "fr"
languageChoices = (english, french)
languageKey = "interface/language"


class LanguageNotifier(QObject):
    """Announces a switch; the new language code goes with it."""

    languageChanged = Signal(str)


notifier = LanguageNotifier()
currentCode = english
qtTranslator: QTranslator | None = None


def systemDefaultLanguage() -> str:
    """French when Windows itself is in French, English otherwise."""
    return french if QLocale.system().language() == QLocale.Language.French else english


def loadLanguage() -> str:
    value = settingsService.openSettings().value(languageKey, None)
    return value if value in languageChoices else systemDefaultLanguage()


def currentLanguage() -> str:
    return currentCode


def setLanguage(language: str, persist: bool = True) -> None:
    """Switch the app to language; views retranslate on languageChanged."""
    global currentCode
    if language not in languageChoices:
        raise ValueError(f"Unsupported language: {language}")
    changed = language != currentCode
    currentCode = language
    if persist:
        settingsService.writeValue(languageKey, language)
    installQtTranslation(language)
    if changed:
        notifier.languageChanged.emit(language)


def installQtTranslation(language: str) -> None:
    """Qt's own button texts (OK, Cancel, Yes, No) in the chosen language."""
    global qtTranslator
    application = QCoreApplication.instance()
    if application is None:
        return
    if qtTranslator is not None:
        application.removeTranslator(qtTranslator)
        qtTranslator = None
    if language == english:
        return
    translator = QTranslator(application)
    folder = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    if translator.load(f"qtbase_{language}", folder):
        application.installTranslator(translator)
        qtTranslator = translator
    else:
        logger.warning("No Qt translation for %s in %s", language, folder)


def tr(key: str, **values: object) -> str:
    """The text for key in the current language, with {placeholders} filled in."""
    entry = strings.get(key)
    if entry is None:
        logger.error("Missing string %s", key)
        return key
    text = entry[1] if currentCode == french else entry[0]
    return text.format(**values) if values else text
