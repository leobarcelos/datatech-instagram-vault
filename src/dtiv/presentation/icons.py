"""Small built-in DTIV icon set.

The product mark is deliberately a generic camera outline rather than a copy of
Instagram's trademarked application icon.  It keeps the visual association with
photography while remaining recognizably DTIV through the neon-red accent.
"""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap

from dtiv.presentation.style import ACCENT_COLOR


def camera_pixmap(size: int = 48, color: str = ACCENT_COLOR) -> QPixmap:
    size = max(16, int(size))
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing, True)

    stroke = max(2.0, size * 0.065)
    pen = QPen(QColor(color), stroke)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)

    inset = stroke * 0.9
    body = QRectF(inset, size * 0.16, size - inset * 2, size * 0.72)
    radius = size * 0.20
    painter.drawRoundedRect(body, radius, radius)

    lens_radius = size * 0.18
    center = QPointF(size * 0.50, size * 0.52)
    painter.drawEllipse(center, lens_radius, lens_radius)

    flash_radius = max(1.8, size * 0.045)
    painter.setBrush(QColor(color))
    painter.setPen(Qt.NoPen)
    painter.drawEllipse(QPointF(size * 0.73, size * 0.32), flash_radius, flash_radius)

    painter.end()
    return pixmap


def camera_icon(size: int = 48, color: str = ACCENT_COLOR) -> QIcon:
    return QIcon(camera_pixmap(size=size, color=color))
