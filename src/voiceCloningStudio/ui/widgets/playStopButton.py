"""The Play/Stop toggle shared by Reference Clip and Saved Voices."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPaintEvent, QPalette, QPen
from PySide6.QtWidgets import QPushButton, QStyle, QStyleOptionButton, QWidget

from voiceCloningStudio.services.languageService import tr

# (background, border, text)
lightPlay = ("#c8e6cf", "#8dbb99", "#153d22")
lightStop = ("#f2cfcd", "#cf9693", "#5a1c19")
darkPlay = ("#2b5c3b", "#4b8060", "#eff9f1")
darkStop = ("#733837", "#a25a58", "#fff1f0")


class PlayStopButton(QPushButton):
    """Green Play when idle, red Stop while this section is playing."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.showsStop = False
        self.stableHint = QSize()
        self.stableMinimumHint = QSize()
        self.retranslate()

    def retranslate(self) -> None:
        """Measure both labels, so the button keeps one width."""
        hints: list[QSize] = []
        minimums: list[QSize] = []
        for key in ("buttonPlay", "buttonStop"):
            self.setText(tr(key))
            hints.append(super().sizeHint())
            minimums.append(super().minimumSizeHint())
        self.stableHint = QSize(
            max(size.width() for size in hints), max(size.height() for size in hints)
        )
        self.stableMinimumHint = QSize(
            max(size.width() for size in minimums), max(size.height() for size in minimums)
        )
        self.setPlaying(self.showsStop)
        self.updateGeometry()

    def setPlaying(self, playing: bool) -> None:
        self.showsStop = playing
        self.setText(tr("buttonStop" if playing else "buttonPlay"))
        self.update()

    def sizeHint(self) -> QSize:
        if self.stableHint.isValid():
            return QSize(self.stableHint)
        return super().sizeHint()

    def minimumSizeHint(self) -> QSize:
        if self.stableMinimumHint.isValid():
            return QSize(self.stableMinimumHint)
        return super().minimumSizeHint()

    def colours(self) -> tuple[QColor, QColor, QColor]:
        """Background, border, and text for the theme in use now."""
        palette = self.palette()
        dark = palette.color(QPalette.ColorRole.Window).lightness() < 128
        if self.showsStop:
            chosen = darkStop if dark else lightStop
        else:
            chosen = darkPlay if dark else lightPlay
        background, border, text = (QColor(value) for value in chosen)
        if not self.isEnabled():
            window = palette.color(QPalette.ColorRole.Window)
            faded = QColor(
                round(window.red() * 0.75 + background.red() * 0.25),
                round(window.green() * 0.75 + background.green() * 0.25),
                round(window.blue() * 0.75 + background.blue() * 0.25),
            )
            edge = QColor(
                round(window.red() * 0.7 + border.red() * 0.3),
                round(window.green() * 0.7 + border.green() * 0.3),
                round(window.blue() * 0.7 + border.blue() * 0.3),
            )
            return (
                faded,
                edge,
                palette.color(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText),
            )
        return background, border, text

    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        if event.type() in (
            QEvent.Type.PaletteChange,
            QEvent.Type.ApplicationPaletteChange,
            QEvent.Type.EnabledChange,
        ):
            self.update()
        elif event.type() in (QEvent.Type.FontChange, QEvent.Type.StyleChange):
            if hasattr(self, "stableHint") and self.stableHint.isValid():
                self.retranslate()

    def visibleRect(self) -> QRectF:
        """The area a standard button draws in; Windows leaves a margin inside the widget."""
        ratio = self.devicePixelRatioF()
        image = QImage(
            round(self.width() * ratio), round(self.height() * ratio),
            QImage.Format.Format_ARGB32_Premultiplied,
        )
        image.setDevicePixelRatio(ratio)
        image.fill(Qt.GlobalColor.transparent)
        painter = QPainter(image)
        option = QStyleOptionButton()
        self.initStyleOption(option)
        option.state = QStyle.StateFlag.State_Enabled
        self.style().drawControl(
            QStyle.ControlElement.CE_PushButtonBevel, option, painter, self
        )
        painter.end()
        middleX, middleY = image.width() // 2, image.height() // 2
        rows = [y for y in range(image.height()) if image.pixelColor(middleX, y).alpha() > 0]
        columns = [
            x for x in range(image.width()) if image.pixelColor(x, middleY).alpha() > 0
        ]
        if not rows or not columns:
            return QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        return QRectF(
            columns[0] / ratio,
            rows[0] / ratio,
            (columns[-1] - columns[0] + 1) / ratio,
            (rows[-1] - rows[0] + 1) / ratio,
        ).adjusted(0.5, 0.5, -0.5, -0.5)

    def paintEvent(self, _event: QPaintEvent) -> None:
        background, border, text = self.colours()
        if self.isEnabled():
            if self.isDown():
                background = background.darker(115)
            elif self.underMouse():
                background = background.lighter(110) if background.lightness() < 128 else (
                    background.darker(105)
                )
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.visibleRect()
        focused = self.hasFocus() and self.isEnabled()
        painter.setPen(QPen(text if focused else border, 1.5 if focused else 1.0))
        painter.setBrush(background)
        painter.drawRoundedRect(rect, 4, 4)
        painter.setPen(text)
        painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self.text())
