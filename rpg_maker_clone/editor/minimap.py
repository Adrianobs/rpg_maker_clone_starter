"""Widget de minimapa exibindo a visão geral do mapa e o retângulo de viewport."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget

from core.drawing_tools import EMPTY_TILE


class MinimapWidget(QWidget):
    """Exibe uma miniatura do mapa inteiro e o retângulo da área visível atual."""

    def __init__(
        self,
        map_data: dict[str, Any] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.map_data: dict[str, Any] = map_data or {"largura": 1, "altura": 1, "camadas": []}
        self.viewport_rect = QRectF(0.0, 0.0, 1.0, 1.0)
        self.setMinimumSize(140, 100)

    def set_map_data(self, map_data: dict[str, Any]) -> None:
        """Atualiza os dados do mapa renderizado no minimapa."""
        self.map_data = map_data
        self.update()

    def set_viewport_rect(self, normalized_rect: QRectF) -> None:
        """Atualiza o retângulo normalizado (0..1) da área visível do canvas."""
        self.viewport_rect = QRectF(normalized_rect)
        self.update()

    def paintEvent(self, _event: Any) -> None:
        """Desenha as camadas simplificadas e o contorno da área visível."""
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(24, 28, 34))

        width = max(1, int(self.map_data.get("largura", 1)))
        height = max(1, int(self.map_data.get("altura", 1)))
        cell_w = self.width() / width
        cell_h = self.height() / height

        for layer in self.map_data.get("camadas", []):
            grid = layer.get("dados", [])
            for y, row in enumerate(grid):
                for x, tile_id in enumerate(row):
                    if tile_id == EMPTY_TILE:
                        continue
                    color = QColor.fromHsv((tile_id * 47) % 360, 130, 200)
                    painter.fillRect(
                        QRectF(x * cell_w, y * cell_h, max(1.0, cell_w), max(1.0, cell_h)),
                        color,
                    )

        vx = max(0.0, min(1.0, self.viewport_rect.x())) * self.width()
        vy = max(0.0, min(1.0, self.viewport_rect.y())) * self.height()
        vw = max(0.0, min(1.0, self.viewport_rect.width())) * self.width()
        vh = max(0.0, min(1.0, self.viewport_rect.height())) * self.height()

        painter.setPen(QPen(QColor(255, 220, 60), 2))
        painter.drawRect(QRectF(vx, vy, max(2.0, vw), max(2.0, vh)))
