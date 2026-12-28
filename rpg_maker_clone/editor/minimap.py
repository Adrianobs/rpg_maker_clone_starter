"""Widget de minimapa exibindo a visão geral do mapa e o retângulo de viewport."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget

from core.drawing_tools import EMPTY_TILE
from editor.tileset_palette import QtTilesetCache


class MinimapWidget(QWidget):
    """Exibe uma miniatura do mapa inteiro e o retângulo da área visível atual."""

    def __init__(
        self,
        map_data: dict[str, Any] | None = None,
        is_layer_visible: Callable[[int], bool] | None = None,
        tileset_cache: QtTilesetCache | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.map_data: dict[str, Any] = map_data or {"largura": 1, "altura": 1, "camadas": []}
        self._is_layer_visible = is_layer_visible
        self.tileset_cache = tileset_cache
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
        """Desenha as camadas visíveis simplificadas e o contorno da área visível."""
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(24, 28, 34))

        width = max(1, int(self.map_data.get("largura", 1)))
        height = max(1, int(self.map_data.get("altura", 1)))
        cell_w = self.width() / width
        cell_h = self.height() / height

        for layer_idx, layer in enumerate(self.map_data.get("camadas", [])):
            if not bool(layer.get("visivel", True)):
                continue
            if self._is_layer_visible is not None and not self._is_layer_visible(layer_idx):
                continue
            opacity = float(layer.get("opacidade", 1.0))
            painter.setOpacity(max(0.0, min(1.0, opacity)))
            grid = layer.get("dados", [])
            for y, row in enumerate(grid):
                for x, tile_id in enumerate(row):
                    if tile_id == EMPTY_TILE:
                        continue
                    target_rect = QRectF(
                        x * cell_w,
                        y * cell_h,
                        max(1.0, cell_w),
                        max(1.0, cell_h),
                    )
                    tile_pm = (
                        self.tileset_cache.get_tile_pixmap(tile_id)
                        if self.tileset_cache is not None
                        else None
                    )
                    if tile_pm is not None:
                        painter.drawPixmap(target_rect, tile_pm, QRectF(tile_pm.rect()))
                    else:
                        color = QColor.fromHsv((tile_id * 47) % 360, 130, 200)
                        painter.fillRect(target_rect, color)

        painter.setOpacity(1.0)
        vx_norm = max(0.0, min(1.0, self.viewport_rect.x()))
        vy_norm = max(0.0, min(1.0, self.viewport_rect.y()))
        vw_norm = max(0.0, min(1.0 - vx_norm, self.viewport_rect.width()))
        vh_norm = max(0.0, min(1.0 - vy_norm, self.viewport_rect.height()))

        vx = vx_norm * self.width()
        vy = vy_norm * self.height()
        vw = max(2.0, vw_norm * self.width())
        vh = max(2.0, vh_norm * self.height())

        painter.setPen(QPen(QColor(255, 220, 60), 2))
        painter.drawRect(QRectF(vx, vy, min(vw, self.width() - vx - 1), min(vh, self.height() - vy - 1)))
