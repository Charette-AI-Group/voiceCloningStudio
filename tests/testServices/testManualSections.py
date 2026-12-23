"""Tests for finding a section of the manual by its heading."""

from __future__ import annotations

from voiceCloningStudio import appConfig
from voiceCloningStudio.services import manualSections


def testASectionIsNamedAsGitHubNamesIt() -> None:
    assert manualSections.sectionOf("Saved Voices") == "saved-voices"
    assert manualSections.sectionOf("1. Choose a **voice** (Voice tab)") == (
        "1-choose-a-voice-voice-tab")


def testHeadingsAreFoundInOrderAndCodeFencesAreSkipped() -> None:
    text = "# Top\n\n## One\n\n```\n# not a heading\n```\n\n### Two `x`\n"
    headings = manualSections.headingsOf(text)
    assert [(h.level, h.text) for h in headings] == [(1, "Top"), (2, "One"), (3, "Two x")]


def testTheShippedManualsHaveTheirSections() -> None:
    for path in (appConfig.manualPath, appConfig.manualPath.with_name("README.fr.md")):
        headings = manualSections.headingsOf(path.read_text(encoding="utf-8"))
        assert len(headings) >= 5
        assert manualSections.headingFor(path.read_text(encoding="utf-8"),
                                         headings[-1].section) == headings[-1]


def testASectionUrlPointsAtTheHeading() -> None:
    assert manualSections.sectionUrl("https://example.invalid/m#old", "language") == (
        "https://example.invalid/m#language")
    assert manualSections.sectionUrl("https://example.invalid/m", "") == (
        "https://example.invalid/m")
