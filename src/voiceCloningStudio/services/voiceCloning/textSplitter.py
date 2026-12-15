"""Breaking a script into pieces XTTS can speak in one go.

XTTS v2 starts to garble or cut off text past roughly 250 characters, so a long
script is spoken sentence by sentence and the pieces are joined afterwards.
"""

from __future__ import annotations

import re

from voiceCloningStudio import appConfig

# A sentence ends at . ! ? or an ellipsis, then optional closing quotes or
# brackets (French puts a space before the closing guillemet), then whitespace
# or the end of the paragraph. Decimals like 3.50 have no space and stay whole.
sentencePattern = re.compile(r".+?(?:[.!?…]+(?:\s?[»”\"')\]])*(?=\s|$)|$)", re.DOTALL)
clauseBreak = re.compile(r"(?<=[,;:])\s+")

# Words whose trailing period is not the end of a sentence, per language.
abbreviationsByLanguage: dict[str, frozenset[str]] = {
    "en": frozenset({"mr", "mrs", "ms", "dr", "prof", "st", "jr", "sr", "vs", "e.g", "i.e",
                     "cf", "fig", "vol", "no", "approx"}),
    "fr": frozenset({"m", "mm", "mme", "mmes", "mlle", "mlles", "mgr", "dr", "pr", "me",
                     "st", "ste", "cf", "p", "ex", "env", "fig", "vol", "av", "apr", "j.-c"}),
}


def splitIntoChunks(
    text: str, language: str = "en", maxCharacters: int = appConfig.maxChunkCharacters
) -> list[str]:
    """Sentences short enough to speak, in reading order. Each line is its own paragraph."""
    chunks: list[str] = []
    for line in text.splitlines():
        paragraph = " ".join(line.split())
        if not paragraph:
            continue
        for sentence in splitSentences(paragraph, language):
            chunks.extend(fitToLength(sentence, maxCharacters))
    return chunks


def splitSentences(paragraph: str, language: str = "en") -> list[str]:
    abbreviations = abbreviationsByLanguage.get(language, abbreviationsByLanguage["en"])
    pieces = [match.group().strip() for match in sentencePattern.finditer(paragraph)]
    sentences: list[str] = []
    for piece in pieces:
        if not piece:
            continue
        if sentences and endsWithAbbreviation(sentences[-1], abbreviations):
            sentences[-1] = f"{sentences[-1]} {piece}"
        else:
            sentences.append(piece)
    return sentences


def endsWithAbbreviation(sentence: str, abbreviations: frozenset[str]) -> bool:
    if not sentence.endswith("."):
        return False
    lastWord = sentence.split()[-1].rstrip(".").lower()
    return lastWord in abbreviations


def fitToLength(sentence: str, maxCharacters: int) -> list[str]:
    """A sentence too long to speak, cut at commas first and between words second."""
    if len(sentence) <= maxCharacters:
        return [sentence]
    return packPieces(clauseBreak.split(sentence), maxCharacters)


def packPieces(pieces: list[str], maxCharacters: int) -> list[str]:
    chunks: list[str] = []
    current = ""
    for piece in pieces:
        if len(piece) > maxCharacters and " " in piece:
            if current:
                chunks.append(current)
                current = ""
            chunks.extend(packPieces(piece.split(), maxCharacters))
            continue
        candidate = f"{current} {piece}".strip()
        if current and len(candidate) > maxCharacters:
            chunks.append(current)
            current = piece
        else:
            current = candidate
    if current:
        chunks.append(current)
    return chunks

