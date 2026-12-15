"""Tests for the text to read aloud while recording."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QMimeData
from PySide6.QtWidgets import QApplication, QSizePolicy

from voiceCloningStudio.services import languageService, stringTable
from voiceCloningStudio.services.voiceCloning import readAloudService
from voiceCloningStudio.ui.voiceCloning.readAloudView import ReadAloudView

english, french = stringTable.strings["readAloudExample"]


@pytest.fixture
def makeView(qtbot):
    def make() -> ReadAloudView:
        view = ReadAloudView()
        qtbot.addWidget(view)
        return view

    return make


def testStartsWithTheExample(makeView) -> None:
    view = makeView()

    assert view.text() == english
    assert view.titleLabel.text() == "&Text To Read:"
    assert view.restoreButton.text() == "Restore Example"
    assert not view.restoreButton.isEnabled()
    font = view.textEdit.font()
    assert font.pointSizeF() >= 1.35 * QApplication.font().pointSizeF()
    assert font.bold()
    assert not view.titleLabel.font().bold()


def testTypedTextIsSavedAndComesBack(makeView, qtbot) -> None:
    view = makeView()

    view.textEdit.setPlainText("Hello, this is my own text.")
    qtbot.waitUntil(lambda: readAloudService.loadText() != "", timeout=3000)

    assert readAloudService.loadText() == "Hello, this is my own text."
    assert view.restoreButton.isEnabled()
    assert makeView().text() == "Hello, this is my own text."


def testClosingSavesWithoutWaiting(makeView) -> None:
    view = makeView()
    view.textEdit.setPlainText("Typed just before closing.")

    view.shutdown()

    assert readAloudService.loadText() == "Typed just before closing."


def testTheExampleFollowsTheLanguage(makeView) -> None:
    view = makeView()

    languageService.setLanguage(languageService.french, persist=False)

    assert view.text() == french
    assert view.titleLabel.text() == "&Texte à lire :"
    assert view.restoreButton.text() == "Rétablir l'exemple"


def testAClearedBoxGetsTheExampleNextTime(makeView) -> None:
    view = makeView()
    view.textEdit.setPlainText("")
    view.shutdown()

    assert view.restoreButton.isEnabled()
    assert makeView().text() == english


def testTheUsersTextSurvivesALanguageChange(makeView) -> None:
    view = makeView()
    view.textEdit.setPlainText("Mon propre texte.")

    languageService.setLanguage(languageService.french, persist=False)
    languageService.setLanguage(languageService.english, persist=False)

    assert view.text() == "Mon propre texte."


def testRestoreExampleReplacesTheText(makeView) -> None:
    view = makeView()
    view.textEdit.setPlainText("Something else.")

    view.restoreButton.click()

    assert view.text() == english
    assert readAloudService.loadText() == ""
    assert not view.restoreButton.isEnabled()


def testPastingRichTextKeepsOnlyTheText(makeView) -> None:
    view = makeView()
    view.textEdit.clear()
    mime = QMimeData()
    mime.setHtml("<p style='color:red'><b>Bold</b> and <i>italic</i></p>")
    mime.setText("Bold and italic")

    # What paste() does with the clipboard's contents; the real clipboard is
    # left alone, since a test-owned clipboard crashes the offscreen plugin at exit.
    view.textEdit.insertFromMimeData(mime)

    assert view.text() == "Bold and italic"
    assert "<" not in view.textEdit.document().toPlainText()
    assert not view.textEdit.document().toHtml().count("color:red")


def testTheBoxGrowsWithTheWindowButKeepsFourLines(makeView) -> None:
    view = makeView()
    edit = view.textEdit

    assert edit.sizePolicy().verticalPolicy() == QSizePolicy.Policy.Expanding
    assert edit.maximumHeight() > 10000
    assert edit.minimumHeight() >= 4 * edit.fontMetrics().lineSpacing()
