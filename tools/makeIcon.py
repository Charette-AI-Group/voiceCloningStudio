"""Generate the Voice Cloning Studio application icon.

Draws the artwork with QPainter at each icon size (so small sizes stay
crisp instead of being mushy downscales) and packs the PNGs into a
multi-resolution .ico. Run it after changing the design:

    .venv\\Scripts\\python.exe tools\\makeIcon.py

The design: a rounded-square badge (same shape as the other Charette AI Group
apps) with a warm rose-to-amber gradient, holding a white studio microphone.
Sound waves on the left, in white, are the voice going in; the same waves on
the right, in pale gold, are the copy coming out - a cloned voice.
"""

from __future__ import annotations

import struct
import sys
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QApplication

projectRoot = Path(__file__).resolve().parents[1]
outputFile = projectRoot / "src" / "voiceCloningStudio" / "resources" / "voiceCloningStudio.ico"
previewFile = projectRoot / "src" / "voiceCloningStudio" / "resources" / "voiceCloningStudio.png"

iconSizes = (16, 24, 32, 48, 64, 128, 256)

backgroundTop = QColor("#9F1239")
backgroundBottom = QColor("#EA580C")
microphoneColor = QColor("#FFFFFF")
grilleColor = QColor("#BE123C")
voiceWaveColor = QColor("#FFFFFF")
copyWaveColor = QColor("#FDE68A")

# Where the sound waves spread from, on the microphone's centre line (fractions of the size).
waveCenterY = 0.40


def drawIcon(size: int) -> QPixmap:
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)

    # Small icons need proportionally tighter corners and roomier artwork,
    # or the symbol collapses into an unreadable blob.
    small = size < 32
    cornerRadius = size * (0.18 if small else 0.22)

    # Rounded-square background with the app's rose/amber gradient.
    gradient = QLinearGradient(QPointF(0, 0), QPointF(0, size))
    gradient.setColorAt(0.0, backgroundTop)
    gradient.setColorAt(1.0, backgroundBottom)
    painter.setBrush(gradient)
    painter.drawRoundedRect(QRectF(0, 0, size, size), cornerRadius, cornerRadius)

    drawWaves(painter, size)
    drawMicrophone(painter, size)

    painter.end()
    return pixmap


def drawMicrophone(painter: QPainter, size: int) -> None:
    """A studio microphone: capsule head, U-shaped cradle, short stem and base."""
    small = size < 32
    centerX = size * 0.5

    headWidth = size * (0.30 if small else 0.26)
    headTop = size * (0.12 if small else 0.13)
    headHeight = size * (0.40 if small else 0.38)
    head = QRectF(centerX - headWidth / 2, headTop, headWidth, headHeight)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(microphoneColor)
    painter.drawRoundedRect(head, headWidth / 2, headWidth / 2)

    if size >= 48:  # at 32 px the grille lines blur into the head
        drawGrille(painter, size, head)

    strokeWidth = size * (0.075 if small else 0.055)
    pen = QPen(microphoneColor, strokeWidth)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)

    # The cradle: a U that cups the lower part of the head.
    cradleHalf = headWidth / 2 + size * (0.09 if small else 0.08)
    cradleTop = headTop + headHeight * 0.40
    cradleBottom = headTop + headHeight + size * (0.09 if small else 0.08)
    cradle = QPainterPath(QPointF(centerX - cradleHalf, cradleTop))
    cradle.lineTo(centerX - cradleHalf, cradleBottom - cradleHalf)
    cradle.arcTo(
        QRectF(centerX - cradleHalf, cradleBottom - cradleHalf * 2, cradleHalf * 2, cradleHalf * 2),
        180,
        180,
    )
    cradle.lineTo(centerX + cradleHalf, cradleTop)
    painter.drawPath(cradle)

    # Stem and base.
    stemTop = cradleBottom
    baseY = size * (0.87 if small else 0.86)
    painter.drawLine(QPointF(centerX, stemTop), QPointF(centerX, baseY))
    baseHalf = size * (0.15 if small else 0.13)
    painter.drawLine(QPointF(centerX - baseHalf, baseY), QPointF(centerX + baseHalf, baseY))
    painter.setPen(Qt.PenStyle.NoPen)


def drawGrille(painter: QPainter, size: int, head: QRectF) -> None:
    """Faint lines across the head, like the mesh of a studio microphone."""
    painter.save()
    clip = QPainterPath()
    clip.addRoundedRect(head, head.width() / 2, head.width() / 2)
    painter.setClipPath(clip)
    pen = QPen(grilleColor, max(1.0, size * 0.012))
    painter.setPen(pen)
    for fraction in (0.22, 0.36, 0.50):
        y = head.top() + head.height() * fraction
        painter.drawLine(QPointF(head.left(), y), QPointF(head.right(), y))
    painter.restore()


def drawWaves(painter: QPainter, size: int) -> None:
    """White waves on the left (the voice) and matching gold waves on the right (the copy)."""
    small = size < 32
    # At 16-24 px two arcs per side merge into a smudge; one bold arc per side still reads.
    radii = (0.27,) if small else (0.25, 0.345)
    strokeWidth = size * (0.075 if small else 0.05)
    span = 50 if small else 55

    center = QPointF(size * 0.5, size * waveCenterY)
    for index, radius in enumerate(radii):
        for side, color in ((-1, voiceWaveColor), (1, copyWaveColor)):
            # The outer wave of each side fades a little, like sound dying away.
            waveColor = QColor(color)
            if index > 0:
                waveColor.setAlpha(190)
            drawWaveArc(painter, center, size * radius, side, span, waveColor, strokeWidth)


def drawWaveArc(
    painter: QPainter,
    center: QPointF,
    radius: float,
    side: int,
    span: float,
    color: QColor,
    strokeWidth: float,
) -> None:
    pen = QPen(color, strokeWidth)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    circle = QRectF(center.x() - radius, center.y() - radius, radius * 2, radius * 2)
    # Qt angles: 0 is 3 o'clock, growing counter-clockwise, in 1/16 of a degree.
    startAngle = -span if side > 0 else 180 - span
    painter.drawArc(circle, int(startAngle * 16), int(span * 2 * 16))
    painter.setPen(Qt.PenStyle.NoPen)


def pngBytes(pixmap: QPixmap) -> bytes:
    # The QByteArray must outlive the QBuffer that writes into it.
    byteArray = QByteArray()
    buffer = QBuffer(byteArray)
    buffer.open(QBuffer.OpenModeFlag.WriteOnly)
    pixmap.save(buffer, "PNG")
    buffer.close()
    return bytes(byteArray)


def packIco(images: list[tuple[int, bytes]]) -> bytes:
    """Build an .ico holding PNG-compressed images (Windows Vista+)."""
    header = struct.pack("<HHH", 0, 1, len(images))
    entrySize = 16
    offset = len(header) + entrySize * len(images)

    entries, payloads = [], []
    for size, data in images:
        # 0 in the size byte means 256 in the ICO format.
        dimension = 0 if size >= 256 else size
        entries.append(
            struct.pack("<BBBBHHII", dimension, dimension, 0, 0, 1, 32, len(data), offset)
        )
        payloads.append(data)
        offset += len(data)

    return header + b"".join(entries) + b"".join(payloads)


def main() -> int:
    app = QApplication(sys.argv)  # noqa: F841 - QPixmap needs an application

    outputFile.parent.mkdir(parents=True, exist_ok=True)
    images = [(size, pngBytes(drawIcon(size))) for size in iconSizes]
    outputFile.write_bytes(packIco(images))
    drawIcon(256).save(str(previewFile), "PNG")

    sizeList = ", ".join(str(size) for size in iconSizes)
    print(f"Wrote {outputFile.relative_to(projectRoot)} ({sizeList} px)")
    print(f"Wrote {previewFile.relative_to(projectRoot)} (256 px preview)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
