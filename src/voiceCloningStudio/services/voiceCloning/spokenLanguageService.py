"""The spoken language of generated speech: English, French, or Quebec French.

It starts as the interface language (Options > Language), and follows it when
that changes. The Generate tab can also choose it directly, and that choice is
kept for the next run.

The voice models know only English and French, except F5-TTS, which can use a
Quebec French model. For the others, Quebec French is spoken as French.
"""

from __future__ import annotations

from voiceCloningStudio.services import languageService, settingsService

english = "en"
french = "fr"
quebecFrench = "fr-ca"
spokenChoices = (english, french, quebecFrench)
spokenLanguageKey = "generate/spokenLanguage"
# The one model with a Quebec French voice model (engines/f5tts/worker.py).
quebecModelEngineId = "f5tts"


def engineLanguage(spoken: str) -> str:
    """The language a model is asked for: Quebec French is French to the models."""
    return french if spoken == quebecFrench else spoken


def usesQuebecModel(spoken: str, engineId: str) -> bool:
    return spoken == quebecFrench and engineId == quebecModelEngineId


def loadSpokenLanguage() -> str:
    """The saved choice, or the interface language when there is none."""
    value = settingsService.openSettings().value(spokenLanguageKey, None)
    if isinstance(value, str) and value in spokenChoices:
        return value
    return languageService.currentLanguage()


def saveSpokenLanguage(spoken: str) -> None:
    if spoken not in spokenChoices:
        raise ValueError(f"Unsupported spoken language: {spoken}")
    settingsService.writeValue(spokenLanguageKey, spoken)
