"""The text to read aloud while recording a reference clip."""

from __future__ import annotations

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from voiceCloningStudio.services import languageService
from voiceCloningStudio.services.languageService import tr
from voiceCloningStudio.services.voiceCloning import readAloudService

# Save this long after the last keystroke, not on every one.
saveDelayMilliseconds = 800
# The box takes whatever height the tab has spare, but never less than this.
minimumLines = 4
# Larger and bold, so the passage reads easily and stands apart from the controls.
fontScale = 1.4


class ReadAloudView(QWidget):
    """An editable passage, remembered between runs; the example until the user changes it."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.saveTimer = QTimer(self)
        self.saveTimer.setSingleShot(True)
        self.saveTimer.setInterval(saveDelayMilliseconds)
        self.saveTimer.timeout.connect(self.saveNow)
        self.buildLayout()
        self.retranslate()
        savedText = readAloudService.loadText()
        self.setTextQuietly(savedText or readAloudService.exampleText())
        self.textEdit.textChanged.connect(self.onTextEdited)
        languageService.notifier.languageChanged.connect(self.onLanguageChanged)

    def buildLayout(self) -> None:
        self.titleLabel = QLabel()
        self.restoreButton = QPushButton()
        self.restoreButton.setObjectName("restoreExampleButton")
        self.restoreButton.clicked.connect(self.restoreExample)
        # QPlainTextEdit keeps only the text of whatever is pasted into it.
        self.textEdit = QPlainTextEdit()
        self.textEdit.setObjectName("readAloudEdit")
        self.textEdit.setTabChangesFocus(True)
        self.titleLabel.setBuddy(self.textEdit)
        self.sizeTextEdit()

        header = QHBoxLayout()
        header.addWidget(self.titleLabel)
        header.addStretch(1)
        header.addWidget(self.restoreButton)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(header)
        layout.addWidget(self.textEdit, 1)

    def sizeTextEdit(self) -> None:
        font = self.textEdit.font()
        font.setPointSizeF(font.pointSizeF() * fontScale)
        font.setBold(True)
        self.textEdit.setFont(font)
        self.textEdit.document().setDocumentMargin(8)
        lineHeight = self.textEdit.fontMetrics().lineSpacing()
        frame = 2 * self.textEdit.frameWidth() + 2 * int(self.textEdit.document().documentMargin())
        self.textEdit.setMinimumHeight(lineHeight * minimumLines + frame)
        self.textEdit.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def retranslate(self) -> None:
        self.titleLabel.setText(tr("readAloudLabel"))
        self.textEdit.setToolTip(tr("readAloudTooltip"))
        self.restoreButton.setText(tr("buttonRestoreExample"))
        self.restoreButton.setToolTip(tr("restoreExampleTooltip"))

    def text(self) -> str:
        return self.textEdit.toPlainText()

    @property
    def isCustom(self) -> bool:
        return readAloudService.isCustomText(self.text())

    def setTextQuietly(self, text: str) -> None:
        self.textEdit.blockSignals(True)
        self.textEdit.setPlainText(text)
        self.textEdit.blockSignals(False)
        self.updateRestoreButton()

    def updateRestoreButton(self) -> None:
        self.restoreButton.setEnabled(self.text() != readAloudService.exampleText())

    def onTextEdited(self) -> None:
        self.updateRestoreButton()
        self.saveTimer.start()

    def onLanguageChanged(self, _language: str) -> None:
        self.retranslate()
        # The user's own text stays; an example (or an empty box) follows the language.
        if not self.isCustom:
            self.setTextQuietly(readAloudService.exampleText())
        self.updateRestoreButton()

    def restoreExample(self) -> None:
        self.setTextQuietly(readAloudService.exampleText())
        self.saveNow()

    def saveNow(self) -> None:
        self.saveTimer.stop()
        readAloudService.saveText(self.text())

    def shutdown(self) -> None:
        """Save what is typed now; the window is closing before the timer would."""
        self.saveNow()
