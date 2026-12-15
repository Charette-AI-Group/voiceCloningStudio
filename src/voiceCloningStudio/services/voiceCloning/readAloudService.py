"""The text the user reads aloud while recording: the examples and the saved copy.

Only text the user wrote is saved. An example, or an empty box, is stored as
"" so the window keeps showing the example in whichever language is current.
"""

from __future__ import annotations

from voiceCloningStudio.services import settingsService, stringTable
from voiceCloningStudio.services.languageService import tr

readAloudKey = "recording/readAloudText"
exampleKey = "readAloudExample"


def exampleText() -> str:
    """The example passage in the current interface language."""
    return tr(exampleKey)


def isCustomText(text: str) -> bool:
    """Whether the text is the user's own: not empty and not one of the examples."""
    stripped = text.strip()
    return bool(stripped) and stripped not in {
        example.strip() for example in stringTable.strings[exampleKey]
    }


def loadText() -> str:
    """The user's saved text, or "" when the example should show."""
    value = settingsService.openSettings().value(readAloudKey, "")
    return value if isinstance(value, str) and isCustomText(value) else ""


def saveText(text: str) -> None:
    settingsService.writeValue(readAloudKey, text if isCustomText(text) else "")
