"""Tests for the read-aloud text: examples and the saved copy."""

from __future__ import annotations

from voiceCloningStudio.services import languageService, stringTable
from voiceCloningStudio.services.voiceCloning import readAloudService


def testTheExampleFollowsTheLanguage() -> None:
    english, french = stringTable.strings["readAloudExample"]
    assert readAloudService.exampleText() == english
    languageService.setLanguage(languageService.french, persist=False)
    assert readAloudService.exampleText() == french


def testExamplesTakeAboutFifteenToThirtySecondsToRead() -> None:
    for example in stringTable.strings["readAloudExample"]:
        # At 2.5 to 3 words a second.
        assert 40 <= len(example.split()) <= 85


def testOnlyTheUsersOwnTextIsSaved() -> None:
    assert readAloudService.loadText() == ""

    readAloudService.saveText("My own words.")
    assert readAloudService.loadText() == "My own words."

    for notCustom in ("", "   \n", stringTable.strings["readAloudExample"][1]):
        readAloudService.saveText(notCustom)
        assert readAloudService.loadText() == ""
