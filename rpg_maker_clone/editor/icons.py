"""Utilitário de ícones programáticos via QPainter para a barra de ferramentas do editor."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPen, QPixmap, QPolygonF

DEFAULT_ICON_COLOR = "#D0D7DE"
ACTIVE_ICON_COLOR = "#FFFFFF"


def _draw_pencil(painter: QPainter, s: float, pen: QPen) -> None:
    painter.setPen(pen)
    body = QPolygonF(
        [
            QPointF(s * 0.25, s * 0.72),
            QPointF(s * 0.68, s * 0.22),
            QPointF(s * 0.80, s * 0.34),
            QPointF(s * 0.37, s * 0.84),
        ]
    )
    painter.drawPolygon(body)
    tip = QPolygonF(
        [
            QPointF(s * 0.25, s * 0.72),
            QPointF(s * 0.37, s * 0.84),
            QPointF(s * 0.16, s * 0.88),
        ]
    )
    painter.setBrush(pen.color())
    painter.drawPolygon(tip)


def _draw_eraser(painter: QPainter, s: float, pen: QPen) -> None:
    painter.setPen(pen)
    body = QPolygonF(
        [
            QPointF(s * 0.22, s * 0.62),
            QPointF(s * 0.56, s * 0.22),
            QPointF(s * 0.84, s * 0.46),
            QPointF(s * 0.50, s * 0.86),
        ]
    )
    painter.drawPolygon(body)
    painter.drawLine(QPointF(s * 0.39, s * 0.42), QPointF(s * 0.67, s * 0.66))
    painter.drawLine(QPointF(s * 0.18, s * 0.86), QPointF(s * 0.84, s * 0.86))


def _draw_bucket(painter: QPainter, s: float, pen: QPen) -> None:
    painter.setPen(pen)
    body = QPolygonF(
        [
            QPointF(s * 0.28, s * 0.38),
            QPointF(s * 0.72, s * 0.38),
            QPointF(s * 0.66, s * 0.84),
            QPointF(s * 0.34, s * 0.84),
        ]
    )
    painter.drawPolygon(body)
    painter.drawArc(QRectF(s * 0.32, s * 0.18, s * 0.36, s * 0.36), 0, 180 * 16)
    drop = QPolygonF(
        [
            QPointF(s * 0.80, s * 0.58),
            QPointF(s * 0.88, s * 0.74),
            QPointF(s * 0.72, s * 0.74),
        ]
    )
    painter.setBrush(pen.color())
    painter.drawPolygon(drop)


def _draw_rectangle(painter: QPainter, s: float, pen: QPen) -> None:
    painter.setPen(pen)
    painter.drawRect(QRectF(s * 0.18, s * 0.24, s * 0.64, s * 0.52))


def _draw_circle(painter: QPainter, s: float, pen: QPen) -> None:
    painter.setPen(pen)
    painter.drawEllipse(QRectF(s * 0.18, s * 0.18, s * 0.64, s * 0.64))


def _draw_triangle(painter: QPainter, s: float, pen: QPen) -> None:
    painter.setPen(pen)
    tri = QPolygonF(
        [
            QPointF(s * 0.50, s * 0.18),
            QPointF(s * 0.84, s * 0.82),
            QPointF(s * 0.16, s * 0.82),
        ]
    )
    painter.drawPolygon(tri)


def _draw_polygon(painter: QPainter, s: float, pen: QPen) -> None:
    painter.setPen(pen)
    poly = QPolygonF(
        [
            QPointF(s * 0.50, s * 0.16),
            QPointF(s * 0.84, s * 0.40),
            QPointF(s * 0.72, s * 0.82),
            QPointF(s * 0.28, s * 0.82),
            QPointF(s * 0.16, s * 0.40),
        ]
    )
    painter.drawPolygon(poly)


def _draw_select(painter: QPainter, s: float, pen: QPen) -> None:
    dash_pen = QPen(pen)
    dash_pen.setStyle(Qt.PenStyle.DashLine)
    painter.setPen(dash_pen)
    painter.drawRect(QRectF(s * 0.18, s * 0.18, s * 0.64, s * 0.64))


def _draw_undo(painter: QPainter, s: float, pen: QPen) -> None:
    painter.setPen(pen)
    painter.drawArc(QRectF(s * 0.22, s * 0.30, s * 0.56, s * 0.52), 0, 180 * 16)
    head = QPolygonF(
        [
            QPointF(s * 0.14, s * 0.48),
            QPointF(s * 0.34, s * 0.34),
            QPointF(s * 0.34, s * 0.62),
        ]
    )
    painter.setBrush(pen.color())
    painter.drawPolygon(head)


def _draw_redo(painter: QPainter, s: float, pen: QPen) -> None:
    painter.setPen(pen)
    painter.drawArc(QRectF(s * 0.22, s * 0.30, s * 0.56, s * 0.52), 0, 180 * 16)
    head = QPolygonF(
        [
            QPointF(s * 0.86, s * 0.48),
            QPointF(s * 0.66, s * 0.34),
            QPointF(s * 0.66, s * 0.62),
        ]
    )
    painter.setBrush(pen.color())
    painter.drawPolygon(head)


def _draw_layer_badge(painter: QPainter, s: float, pen: QPen, number: int) -> None:
    """Desenha um losango de camada com o número (1..5) centralizado."""
    painter.setPen(pen)
    diamond = QPolygonF(
        [
            QPointF(s * 0.50, s * 0.12),
            QPointF(s * 0.88, s * 0.34),
            QPointF(s * 0.50, s * 0.56),
            QPointF(s * 0.12, s * 0.34),
        ]
    )
    painter.drawPolygon(diamond)
    painter.drawLine(QPointF(s * 0.16, s * 0.50), QPointF(s * 0.50, s * 0.70))
    painter.drawLine(QPointF(s * 0.84, s * 0.50), QPointF(s * 0.50, s * 0.70))

    font = QFont("Sans Serif", max(7, int(s * 0.34)))
    font.setBold(True)
    painter.setFont(font)
    painter.drawText(
        QRectF(0.0, s * 0.44, s, s * 0.54),
        Qt.AlignmentFlag.AlignCenter,
        str(number),
    )


def _draw_layer_0(painter: QPainter, s: float, pen: QPen) -> None:
    _draw_layer_badge(painter, s, pen, 1)


def _draw_layer_1(painter: QPainter, s: float, pen: QPen) -> None:
    _draw_layer_badge(painter, s, pen, 2)


def _draw_layer_2(painter: QPainter, s: float, pen: QPen) -> None:
    _draw_layer_badge(painter, s, pen, 3)


def _draw_layer_3(painter: QPainter, s: float, pen: QPen) -> None:
    _draw_layer_badge(painter, s, pen, 4)


def _draw_layer_4(painter: QPainter, s: float, pen: QPen) -> None:
    _draw_layer_badge(painter, s, pen, 5)


def _draw_events(painter: QPainter, s: float, pen: QPen) -> None:
    """Desenha um ícone de evento (balão com exclamação)."""
    painter.setPen(pen)
    painter.drawRoundedRect(QRectF(s * 0.16, s * 0.16, s * 0.68, s * 0.56), s * 0.14, s * 0.14)
    painter.drawLine(QPointF(s * 0.36, s * 0.72), QPointF(s * 0.28, s * 0.86))
    painter.drawLine(QPointF(s * 0.28, s * 0.86), QPointF(s * 0.52, s * 0.72))
    painter.drawLine(QPointF(s * 0.50, s * 0.28), QPointF(s * 0.50, s * 0.50))
    painter.setBrush(pen.color())
    painter.drawEllipse(QRectF(s * 0.45, s * 0.57, s * 0.10, s * 0.10))


def _draw_collision(painter: QPainter, s: float, pen: QPen) -> None:
    """Desenha um ícone de colisão (círculo com barra diagonal de bloqueio)."""
    painter.setPen(pen)
    painter.drawEllipse(QRectF(s * 0.16, s * 0.16, s * 0.68, s * 0.68))
    painter.drawLine(QPointF(s * 0.28, s * 0.28), QPointF(s * 0.72, s * 0.72))


_DRAWERS = {
    "pencil": _draw_pencil,
    "eraser": _draw_eraser,
    "bucket": _draw_bucket,
    "rectangle": _draw_rectangle,
    "circle": _draw_circle,
    "triangle": _draw_triangle,
    "polygon": _draw_polygon,
    "select": _draw_select,
    "undo": _draw_undo,
    "redo": _draw_redo,
    "layer_0": _draw_layer_0,
    "layer_1": _draw_layer_1,
    "layer_2": _draw_layer_2,
    "layer_3": _draw_layer_3,
    "layer_4": _draw_layer_4,
    "events": _draw_events,
    "collision": _draw_collision,
}


def _render_pixmap(name: str, size: int, color: str) -> QPixmap:
    drawer = _DRAWERS[name]
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    pen = QPen(QColor(color))
    pen.setWidthF(max(1.5, size * 0.08))
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    drawer(painter, float(size), pen)
    painter.end()
    return pixmap


def create_icon(
    name: str,
    size: int = 24,
    color: str = DEFAULT_ICON_COLOR,
    active_color: str = ACTIVE_ICON_COLOR,
) -> QIcon:
    """Gera um QIcon vetorial programaticamente via QPainter sem arquivos externos."""
    if name not in _DRAWERS:
        return QIcon()

    icon = QIcon()
    icon.addPixmap(_render_pixmap(name, size, color), QIcon.Mode.Normal, QIcon.State.Off)
    icon.addPixmap(_render_pixmap(name, size, active_color), QIcon.Mode.Normal, QIcon.State.On)
    return icon
