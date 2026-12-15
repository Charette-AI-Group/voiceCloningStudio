"""Tests for splitting a script into speakable chunks."""

from __future__ import annotations

from voiceCloningStudio.services.voiceCloning.textSplitter import splitIntoChunks


def testSplitsEnglishSentences() -> None:
    assert splitIntoChunks("Hello there. How are you? Fine!") == [
        "Hello there.", "How are you?", "Fine!"
    ]


def testFrenchSpacedPunctuationAndGuillemets() -> None:
    assert splitIntoChunks("Bonjour ! « Ça va ? » Oui.", "fr") == [
        "Bonjour !", "« Ça va ? »", "Oui."
    ]


def testEnglishAbbreviationsDoNotEndSentences() -> None:
    assert splitIntoChunks("Dr. Smith is here. Mr. Jones too.", "en") == [
        "Dr. Smith is here.", "Mr. Jones too."
    ]


def testFrenchAbbreviationsDoNotEndSentences() -> None:
    assert splitIntoChunks("M. Dupont est là. Mme. Roy aussi.", "fr") == [
        "M. Dupont est là.", "Mme. Roy aussi."
    ]


def testEachLanguageUsesItsOwnRules() -> None:
    """A lone "M." is French for Monsieur, but in English it ends a sentence."""
    assert splitIntoChunks("I am M. Who are you?", "en") == ["I am M.", "Who are you?"]
    assert splitIntoChunks("Voici M. Roy.", "fr") == ["Voici M. Roy."]


def testDecimalsStayTogether() -> None:
    assert splitIntoChunks("It costs 3.50 dollars. Ok.") == ["It costs 3.50 dollars.", "Ok."]


def testEachLineIsItsOwnParagraph() -> None:
    assert splitIntoChunks("First line\n\n  Second   line  ") == ["First line", "Second line"]


def testBlankTextGivesNothing() -> None:
    assert splitIntoChunks("  \n\n ") == []


def testLongSentenceIsCutAtCommasThenWords() -> None:
    sentence = ", ".join(["several words in a clause"] * 12) + "."
    chunks = splitIntoChunks(sentence, maxCharacters=80)

    assert len(chunks) > 1
    assert all(len(chunk) <= 80 for chunk in chunks)
    assert " ".join(chunks).split() == sentence.split()


def testASingleHugeWordIsKeptWhole() -> None:
    assert splitIntoChunks("x" * 300, maxCharacters=50) == ["x" * 300]

