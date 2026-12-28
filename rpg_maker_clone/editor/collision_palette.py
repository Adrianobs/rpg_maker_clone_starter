"""Paleta dedicada de colisão direcional gerada programaticamente com QPainter/QPixmap."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QIcon,
    QPainter,
    QPen,
    QPixmap,
    QPolygonF,
    QResizeEvent,
)
from PySide6.QtWidgets import (
    QGridLayout,
    QLabel,
    QScrollArea,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from core.collision import (
    BLOCK_DOWN,
    BLOCK_LEFT,
    BLOCK_RIGHT,
    BLOCK_UP,
    COLLISION_BLOCK_ALL,
    COLLISION_FREE,
    FLAG_DIRECTIONAL,
    LVL_0,
    LVL_1,
    LVL_BLK,
    decode_collision,
    is_directional,
    is_full_block,
)

# Catálogo ordenado de códigos exibidos na paleta: (código, rótulo curto)
COLLISION_PALETTE_ENTRIES: tuple[tuple[int, str], ...] = (
    (COLLISION_FREE, "Livre"),
    (COLLISION_BLOCK_ALL, "Bloq."),
    (LVL_0, "LVL 0"),
    (LVL_1, "LVL 1"),
    (LVL_BLK, "LVL BLK"),
    (FLAG_DIRECTIONAL | BLOCK_UP, "Cima"),
    (FLAG_DIRECTIONAL | BLOCK_DOWN, "Baixo"),
    (FLAG_DIRECTIONAL | BLOCK_LEFT, "Esq."),
    (FLAG_DIRECTIONAL | BLOCK_RIGHT, "Dir."),
    (FLAG_DIRECTIONAL | BLOCK_UP | BLOCK_DOWN, "C+B"),
    (FLAG_DIRECTIONAL | BLOCK_LEFT | BLOCK_RIGHT, "E+D"),
    (FLAG_DIRECTIONAL | BLOCK_UP | BLOCK_LEFT, "C+E"),
    (FLAG_DIRECTIONAL | BLOCK_UP | BLOCK_RIGHT, "C+D"),
    (FLAG_DIRECTIONAL | BLOCK_DOWN | BLOCK_LEFT, "B+E"),
    (FLAG_DIRECTIONAL | BLOCK_DOWN | BLOCK_RIGHT, "B+D"),
    (FLAG_DIRECTIONAL | BLOCK_UP | BLOCK_DOWN | BLOCK_LEFT, "C+B+E"),
    (FLAG_DIRECTIONAL | BLOCK_UP | BLOCK_DOWN | BLOCK_RIGHT, "C+B+D"),
    (FLAG_DIRECTIONAL | BLOCK_UP | BLOCK_LEFT | BLOCK_RIGHT, "C+E+D"),
    (FLAG_DIRECTIONAL | BLOCK_DOWN | BLOCK_LEFT | BLOCK_RIGHT, "B+E+D"),
    (FLAG_DIRECTIONAL | BLOCK_UP | BLOCK_DOWN | BLOCK_LEFT | BLOCK_RIGHT, "4 Dir."),
)


def paint_collision_overlay(
    painter: QPainter,
    rect: QRectF,
    code: int,
) -> None:
    """Desenha a representação visual de um código de colisão dentro de ``rect``."""
    x = rect.x()
    y = rect.y()
    w = rect.width()
    h = rect.height()
    cx = x + w / 2.0
    cy = y + h / 2.0

    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    if code == COLLISION_FREE:
        # Borda sutil verde translúcida para célula livre
        painter.fillRect(rect, QColor(46, 204, 113, 35))
        painter.setPen(QPen(QColor(46, 204, 113, 180), 1.0))
        painter.drawRect(rect.adjusted(1.0, 1.0, -1.0, -1.0))
    elif is_full_block(code):
        # Bloqueio total (1 ou LVL_BLK)
        painter.fillRect(rect, QColor(220, 48, 48, 120))
        pen = QPen(QColor(255, 210, 210, 240), max(1.5, min(w, h) * 0.08))
        painter.setPen(pen)
        pad = min(w, h) * 0.22
        painter.drawLine(QPointF(x + pad, y + pad), QPointF(x + w - pad, y + h - pad))
        painter.drawLine(QPointF(x + w - pad, y + pad), QPointF(x + pad, y + h - pad))
        if code == LVL_BLK:
            font = QFont("Sans Serif", max(6, int(min(w, h) * 0.22)))
            font.setBold(True)
            painter.setFont(font)
            painter.setPen(QColor(255, 255, 255))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "BLK")
    elif code == LVL_0 or code == LVL_1:
        is_l0 = code == LVL_0
        bg = QColor(52, 152, 219, 95) if is_l0 else QColor(155, 89, 182, 115)
        border = QColor(133, 193, 233, 230) if is_l0 else QColor(215, 189, 226, 230)
        painter.fillRect(rect, bg)
        painter.setPen(QPen(border, max(1.0, min(w, h) * 0.06)))
        painter.drawRect(rect.adjusted(1.0, 1.0, -1.0, -1.0))
        font = QFont("Sans Serif", max(6, int(min(w, h) * 0.24)))
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QColor(255, 255, 255))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "L0" if is_l0 else "L1")
    elif is_directional(code):
        dirs = decode_collision(code)
        painter.fillRect(rect, QColor(243, 156, 18, 55))
        bar_thickness = max(2.5, min(w, h) * 0.14)
        bar_color = QColor(231, 76, 60, 235)
        arrow_color = QColor(46, 204, 113, 220)
        painter.setPen(Qt.PenStyle.NoPen)

        # Barras vermelhas nas bordas bloqueadas e pequenas setas verdes nas liberadas
        pad = min(w, h) * 0.22
        if dirs["cima"]:
            painter.setBrush(bar_color)
            painter.drawRect(QRectF(x + 1, y + 1, w - 2, bar_thickness))
        else:
            painter.setBrush(arrow_color)
            painter.drawPolygon(
                QPolygonF(
                    [
                        QPointF(cx, y + pad * 0.45),
                        QPointF(cx - pad * 0.4, y + pad * 1.15),
                        QPointF(cx + pad * 0.4, y + pad * 1.15),
                    ]
                )
            )
        if dirs["baixo"]:
            painter.setBrush(bar_color)
            painter.drawRect(QRectF(x + 1, y + h - bar_thickness - 1, w - 2, bar_thickness))
        else:
            painter.setBrush(arrow_color)
            painter.drawPolygon(
                QPolygonF(
                    [
                        QPointF(cx, y + h - pad * 0.45),
                        QPointF(cx - pad * 0.4, y + h - pad * 1.15),
                        QPointF(cx + pad * 0.4, y + h - pad * 1.15),
                    ]
                )
            )
        if dirs["esquerda"]:
            painter.setBrush(bar_color)
            painter.drawRect(QRectF(x + 1, y + 1, bar_thickness, h - 2))
        else:
            painter.setBrush(arrow_color)
            painter.drawPolygon(
                QPolygonF(
                    [
                        QPointF(x + pad * 0.45, cy),
                        QPointF(x + pad * 1.15, cy - pad * 0.4),
                        QPointF(x + pad * 1.15, cy + pad * 0.4),
                    ]
                )
            )
        if dirs["direita"]:
            painter.setBrush(bar_color)
            painter.drawRect(QRectF(x + w - bar_thickness - 1, y + 1, bar_thickness, h - 2))
        else:
            painter.setBrush(arrow_color)
            painter.drawPolygon(
                QPolygonF(
                    [
                        QPointF(x + w - pad * 0.45, cy),
                        QPointF(x + w - pad * 1.15, cy - pad * 0.4),
                        QPointF(x + w - pad * 1.15, cy + pad * 0.4),
                    ]
                )
            )

    painter.restore()


def render_collision_icon(code: int, size: int = 36) -> QPixmap:
    """Gera um ``QPixmap`` representando o código de colisão informado."""
    pixmap = QPixmap(size, size)
    pixmap.fill(QColor(34, 38, 46))
    painter = QPainter(pixmap)
    paint_collision_overlay(painter, QRectF(1.0, 1.0, size - 2.0, size - 2.0), code)
    painter.end()
    return pixmap


class CollisionPalette(QWidget):
    """Paleta de botões para seleção de códigos de colisão direcional e níveis."""

    collision_code_selected = Signal(int)

    def __init__(self, cols: int = 4, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.selected_code: int = COLLISION_BLOCK_ALL
        self.buttons: dict[int, QToolButton] = {}
        self._max_cols = max(1, cols)
        self._display_cols = self._max_cols
        self._ordered_buttons: list[QToolButton] = []

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(6)

        header = QLabel("Paleta de Colisão")
        header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root_layout.addWidget(header)

        self.scroll = QScrollArea(self)
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        grid_host = QWidget(self.scroll)
        self._grid = QGridLayout(grid_host)
        self._grid.setContentsMargins(4, 4, 4, 4)
        self._grid.setSpacing(4)

        for code, label in COLLISION_PALETTE_ENTRIES:
            btn = QToolButton(grid_host)
            btn.setCheckable(True)
            btn.setIcon(QIcon(render_collision_icon(code, size=36)))
            btn.setIconSize(QSize(32, 32))
            btn.setText(label)
            btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            btn.setToolTip(f"{label} (código {code})")
            btn.setObjectName(f"collision_btn_{code}")
            btn.clicked.connect(lambda _checked=False, c=code: self.select_code(c))
            self.buttons[code] = btn
            self._ordered_buttons.append(btn)

        self._relayout_buttons(self._display_cols)
        self.scroll.setWidget(grid_host)
        root_layout.addWidget(self.scroll)
        self._sync_checked()

    def _relayout_buttons(self, cols: int) -> None:
        while self._grid.count():
            self._grid.takeAt(0)
        for idx, btn in enumerate(self._ordered_buttons):
            self._grid.addWidget(btn, idx // cols, idx % cols)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        avail_w = self.scroll.viewport().width()
        if avail_w > 0:
            cell_w = 60
            new_cols = max(1, min(self._max_cols, avail_w // cell_w))
            if new_cols != self._display_cols:
                self._display_cols = new_cols
                self._relayout_buttons(new_cols)

    def _sync_checked(self) -> None:
        for code, btn in self.buttons.items():
            btn.setChecked(code == self.selected_code)

    def select_code(self, code: int) -> None:
        """Seleciona o código de colisão e emite ``collision_code_selected``."""
        self.selected_code = code
        self._sync_checked()
        self.collision_code_selected.emit(code)
