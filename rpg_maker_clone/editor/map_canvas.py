"""Canvas de edição de mapa integrado às ferramentas de core/drawing_tools.py."""

from __future__ import annotations

import math
from collections.abc import Callable
from copy import deepcopy
from typing import Any

from PySide6.QtCore import QPointF, Qt, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPen
from PySide6.QtWidgets import QWidget

from core.drawing_tools import (
    EMPTY_TILE,
    CellChange,
    Point,
    UndoRedoStack,
    apply_bucket,
    apply_circle,
    apply_eraser,
    apply_pencil,
    apply_polygon,
    apply_rectangle,
    apply_triangle,
)
from core.tileset import resolve_tileset_path
from editor.event_inspector import default_event
from editor.tileset_palette import QtTilesetCache

VALID_TOOLS = (
    "pencil",
    "eraser",
    "bucket",
    "rectangle",
    "circle",
    "triangle",
    "polygon",
)

LayerLockCallback = Callable[[int], bool]
LayerVisibilityCallback = Callable[[int], bool]
LayerOpacityCallback = Callable[[int], float]


def create_empty_map(width: int = 16, height: int = 12, layer_count: int = 5) -> dict[str, Any]:
    """Cria uma estrutura de mapa vazia compatível com ``core/drawing_tools.py``."""
    return {
        "largura": width,
        "altura": height,
        "camadas": [
            {
                "nome": f"Camada {i + 1}",
                "dados": [[EMPTY_TILE for _ in range(width)] for _ in range(height)],
            }
            for i in range(layer_count)
        ],
        "eventos": [],
    }


class MapCanvas(QWidget):
    """Canvas interativo com suporte a ferramentas geométricas e desfazer/refazer."""

    map_changed = Signal()
    preview_changed = Signal(list)
    tool_changed = Signal(str)
    event_selected = Signal(dict)
    event_mode_changed = Signal(bool)

    def __init__(
        self,
        map_data: dict[str, Any] | None = None,
        tile_size: int = 32,
        is_layer_locked: LayerLockCallback | None = None,
        is_layer_visible: LayerVisibilityCallback | None = None,
        get_layer_opacity: LayerOpacityCallback | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.map_data: dict[str, Any] = map_data if map_data is not None else create_empty_map()
        self.tile_size = tile_size
        self.active_layer = 0
        self.active_tile_id = 1
        self.tool = "pencil"
        self.filled = True
        self.history = UndoRedoStack()
        self.event_mode = False
        self.events: dict[Point, dict[str, Any]] = {}
        self.selected_event_cell: Point | None = None
        self._load_events_from_map_data()

        self._is_layer_locked = is_layer_locked
        self._is_layer_visible = is_layer_visible
        self._get_layer_opacity = get_layer_opacity
        self.tileset_cache = QtTilesetCache(tile_size=self.tile_size)
        self.tileset_cache.load(resolve_tileset_path(self.map_data.get("tileset_id")), tile_size=self.tile_size)

        self._drag_start: Point | None = None
        self._hover_cell: Point | None = None
        self._preview_points: list[Point] = []
        self._is_painting_pencil = False
        self._pencil_stroke_changes: list[CellChange] = []
        self._pencil_stroke_seen: set[Point] = set()

        self.setMouseTracking(True)
        self._update_minimum_size()

    def _update_minimum_size(self) -> None:
        width = int(self.map_data.get("largura", 16))
        height = int(self.map_data.get("altura", 12))
        self.setMinimumSize(width * self.tile_size, height * self.tile_size)

    @property
    def preview_points(self) -> list[Point]:
        """Retorna cópia dos pontos atualmente em pré-visualização."""
        return list(self._preview_points)

    def _clear_pencil_stroke(self) -> None:
        """Limpa o estado transitório do traço contínuo do pincel."""
        self._is_painting_pencil = False
        self._pencil_stroke_changes.clear()
        self._pencil_stroke_seen.clear()

    def _update_shape_preview(self, end_cell: Point | None) -> None:
        """Atualiza os pontos de pré-visualização para retângulo e círculo."""
        if self._drag_start is None or end_cell is None:
            self._preview_points.clear()
            self.preview_changed.emit([])
            return
        x0, y0 = self._drag_start
        x1, y1 = end_cell
        if self.tool == "rectangle":
            min_x, max_x = sorted((x0, x1))
            min_y, max_y = sorted((y0, y1))
            self._preview_points = [
                (min_x, min_y),
                (max_x, min_y),
                (max_x, max_y),
                (min_x, max_y),
            ]
        elif self.tool == "circle":
            self._preview_points = [self._drag_start, end_cell]
        self.preview_changed.emit(self.preview_points)

    def set_tool(self, tool: str) -> None:
        """Seleciona a ferramenta ativa e limpa a pré-visualização anterior."""
        if tool not in VALID_TOOLS:
            raise ValueError(f"Ferramenta inválida: {tool}")
        self.tool = tool
        self._drag_start = None
        self._clear_pencil_stroke()
        self._preview_points.clear()
        self.preview_changed.emit([])
        self.tool_changed.emit(tool)
        self.update()

    def set_active_layer(self, layer_index: int) -> None:
        """Define a camada ativa para edição."""
        self.active_layer = layer_index
        self._drag_start = None
        self._clear_pencil_stroke()
        self._preview_points.clear()
        self.preview_changed.emit([])
        self.update()

    def set_tileset_path(self, path: object) -> bool:
        """Carrega o PNG de tileset usado ao renderizar as camadas do canvas."""
        loaded = self.tileset_cache.load(path, tile_size=self.tile_size)  # type: ignore[arg-type]
        self.update()
        return loaded

    def set_active_tile_id(self, tile_id: int) -> None:
        """Define o ID do tile usado pelas ferramentas de desenho."""
        self.active_tile_id = tile_id

    def set_event_mode(self, enabled: bool) -> None:
        """Ativa ou desativa o modo de edição de eventos sobreposto às camadas."""
        self.event_mode = bool(enabled)
        self._drag_start = None
        self._clear_pencil_stroke()
        self._preview_points.clear()
        self.preview_changed.emit([])
        self.event_mode_changed.emit(self.event_mode)
        self.update()

    def _event_cell(self, event_data: dict[str, Any]) -> Point | None:
        pos = event_data.get("position")
        if not isinstance(pos, (list, tuple)) or len(pos) < 2:
            return None
        return (int(pos[0]), int(pos[1]))

    def _load_events_from_map_data(self) -> None:
        """Carrega eventos existentes de ``map_data['eventos']`` indexados por célula."""
        self.events.clear()
        for raw_event in self.map_data.get("eventos", []):
            if not isinstance(raw_event, dict):
                continue
            cell = self._event_cell(raw_event)
            if cell is not None:
                self.events[cell] = deepcopy(raw_event)

    def _sync_event_in_map_data(
        self,
        old_cell: Point | None,
        new_cell: Point,
        event_data: dict[str, Any],
    ) -> None:
        """Atualiza ``map_data['eventos']`` in-place evitando duplicatas na mesma célula."""
        eventos = self.map_data.setdefault("eventos", [])
        target_cells = {new_cell}
        if old_cell is not None:
            target_cells.add(old_cell)

        updated = False
        new_eventos: list[dict[str, Any]] = []
        for existing in eventos:
            if not isinstance(existing, dict):
                new_eventos.append(existing)
                continue
            existing_cell = self._event_cell(existing)
            if existing_cell in target_cells:
                if not updated:
                    new_eventos.append(deepcopy(event_data))
                    updated = True
            else:
                new_eventos.append(existing)

        if not updated:
            new_eventos.append(deepcopy(event_data))

        self.map_data["eventos"] = new_eventos

    def update_event(self, event_data: dict[str, Any]) -> None:
        """Atualiza os dados do evento selecionado a partir do inspetor."""
        cell = self._event_cell(event_data)
        if cell is None:
            return
        old_cell = self.selected_event_cell
        if old_cell is not None and old_cell != cell:
            self.events.pop(old_cell, None)
        self.selected_event_cell = cell
        self.events[cell] = deepcopy(event_data)
        self._sync_event_in_map_data(old_cell, cell, event_data)
        self.map_changed.emit()
        self.update()

    def _layer_is_locked(self) -> bool:
        if self._is_layer_locked is None:
            return False
        return bool(self._is_layer_locked(self.active_layer))

    def cell_from_pos(self, pos: QPointF) -> Point | None:
        """Converte uma posição de widget em coordenadas de célula ``(gx, gy)``."""
        gx = int(pos.x() // self.tile_size)
        gy = int(pos.y() // self.tile_size)
        width = int(self.map_data.get("largura", 0))
        height = int(self.map_data.get("altura", 0))
        if 0 <= gx < width and 0 <= gy < height:
            return (gx, gy)
        return None

    def undo(self) -> bool:
        """Desfaz a última operação concluída."""
        if self.history.undo(self.map_data):
            self.map_changed.emit()
            self.update()
            return True
        return False

    def redo(self) -> bool:
        """Refaz a última operação desfeita."""
        if self.history.redo(self.map_data):
            self.map_changed.emit()
            self.update()
            return True
        return False

    def finish_polygon(self) -> bool:
        """Fecha e aplica o polígono em pré-visualização quando houver ao menos 3 vértices."""
        if self.tool != "polygon" or self._layer_is_locked():
            return False
        if len(self._preview_points) < 3:
            return False

        changes = apply_polygon(
            self.map_data,
            self.active_layer,
            self._preview_points,
            self.active_tile_id,
            filled=self.filled,
            history=self.history,
        )
        self._preview_points.clear()
        self.preview_changed.emit([])
        if changes:
            self.map_changed.emit()
        self.update()
        return bool(changes)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        """Processa clique do mouse conforme a ferramenta ativa ou o modo de eventos."""
        if event.button() != Qt.MouseButton.LeftButton:
            return

        cell = self.cell_from_pos(event.position())
        if cell is None:
            return
        gx, gy = cell

        if self.event_mode:
            if cell not in self.events:
                new_event = default_event(event_id=f"event_{gx}_{gy}", x=gx, y=gy)
                self.events[cell] = new_event
                self._sync_event_in_map_data(None, cell, new_event)
            self.selected_event_cell = cell
            self.event_selected.emit(deepcopy(self.events[cell]))
            self.update()
            return

        if self._layer_is_locked():
            return

        if self.tool == "pencil":
            self._is_painting_pencil = True
            self._pencil_stroke_changes.clear()
            self._pencil_stroke_seen = {cell}
            changes = apply_pencil(
                self.map_data,
                self.active_layer,
                gx,
                gy,
                self.active_tile_id,
                history=None,
            )
            if changes:
                self._pencil_stroke_changes.extend(changes)
                self.map_changed.emit()
        elif self.tool == "eraser":
            if apply_eraser(
                self.map_data,
                self.active_layer,
                gx,
                gy,
                history=self.history,
            ):
                self.map_changed.emit()
        elif self.tool == "bucket":
            if apply_bucket(
                self.map_data,
                self.active_layer,
                gx,
                gy,
                self.active_tile_id,
                history=self.history,
            ):
                self.map_changed.emit()
        elif self.tool in ("rectangle", "circle"):
            self._drag_start = cell
            self._hover_cell = cell
            self._update_shape_preview(cell)
        elif self.tool == "triangle":
            self._preview_points.append(cell)
            self.preview_changed.emit(self.preview_points)
            if len(self._preview_points) == 3:
                p1, p2, p3 = self._preview_points
                changes = apply_triangle(
                    self.map_data,
                    self.active_layer,
                    p1,
                    p2,
                    p3,
                    self.active_tile_id,
                    filled=self.filled,
                    history=self.history,
                )
                self._preview_points.clear()
                self.preview_changed.emit([])
                if changes:
                    self.map_changed.emit()
        elif self.tool == "polygon":
            self._preview_points.append(cell)
            self.preview_changed.emit(self.preview_points)

        self.update()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        """Atualiza a célula sob o cursor, traço do pincel ou pré-visualização."""
        self._hover_cell = self.cell_from_pos(event.position())
        if self._is_painting_pencil:
            if self._layer_is_locked():
                self._clear_pencil_stroke()
                return
            if self._hover_cell is not None and self._hover_cell not in self._pencil_stroke_seen:
                self._pencil_stroke_seen.add(self._hover_cell)
                gx, gy = self._hover_cell
                changes = apply_pencil(
                    self.map_data,
                    self.active_layer,
                    gx,
                    gy,
                    self.active_tile_id,
                    history=None,
                )
                if changes:
                    self._pencil_stroke_changes.extend(changes)
                    self.map_changed.emit()
                    self.update()
            return
        if self._drag_start is not None and self.tool in ("rectangle", "circle"):
            self._update_shape_preview(self._hover_cell)
            self.update()
            return
        if self._preview_points or self._drag_start is not None:
            self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        """Conclui o traço do pincel ou ferramentas de arraste (retângulo e círculo)."""
        if event.button() != Qt.MouseButton.LeftButton:
            return
        if self._is_painting_pencil:
            if self._pencil_stroke_changes:
                self.history.push(self._pencil_stroke_changes)
            self._clear_pencil_stroke()
            self.update()
            return
        if self._drag_start is None or self._layer_is_locked():
            if self._drag_start is not None and self._preview_points:
                self._preview_points.clear()
                self.preview_changed.emit([])
            self._drag_start = None
            return

        end_cell = self.cell_from_pos(event.position())
        start_cell = self._drag_start
        self._drag_start = None
        self._preview_points.clear()
        self.preview_changed.emit([])
        if end_cell is None:
            self.update()
            return

        x0, y0 = start_cell
        x1, y1 = end_cell
        changes = []
        if self.tool == "rectangle":
            changes = apply_rectangle(
                self.map_data,
                self.active_layer,
                x0,
                y0,
                x1,
                y1,
                self.active_tile_id,
                filled=self.filled,
                history=self.history,
            )
        elif self.tool == "circle":
            radius = round(math.hypot(x1 - x0, y1 - y0))
            changes = apply_circle(
                self.map_data,
                self.active_layer,
                x0,
                y0,
                radius,
                self.active_tile_id,
                filled=self.filled,
                history=self.history,
            )

        if changes:
            self.map_changed.emit()
        self.update()

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        """Fecha o polígono livre ao dar duplo clique."""
        if event.button() == Qt.MouseButton.LeftButton and self.tool == "polygon":
            self.finish_polygon()

    def paintEvent(self, _event: Any) -> None:
        """Renderiza a grade, as camadas visíveis e a pré-visualização atual."""
        painter = QPainter(self)
        width = int(self.map_data.get("largura", 0))
        height = int(self.map_data.get("altura", 0))
        ts = self.tile_size

        painter.fillRect(0, 0, width * ts, height * ts, QColor(34, 38, 44))

        for layer_index, layer in enumerate(self.map_data.get("camadas", [])):
            if self._is_layer_visible is not None and not self._is_layer_visible(layer_index):
                continue
            opacity = (
                self._get_layer_opacity(layer_index)
                if self._get_layer_opacity is not None
                else 1.0
            )
            painter.setOpacity(max(0.0, min(1.0, opacity)))
            grid = layer.get("dados", [])
            for y, row in enumerate(grid):
                for x, tile_id in enumerate(row):
                    if tile_id == EMPTY_TILE:
                        continue
                    tile_pm = self.tileset_cache.get_tile_pixmap(tile_id)
                    if tile_pm is not None:
                        painter.drawPixmap(x * ts, y * ts, tile_pm)
                    else:
                        color = QColor.fromHsv((tile_id * 47) % 360, 140, 210)
                        painter.fillRect(x * ts, y * ts, ts, ts, color)

        painter.setOpacity(1.0)
        painter.setPen(QPen(QColor(65, 72, 82), 1))
        for x in range(width + 1):
            painter.drawLine(x * ts, 0, x * ts, height * ts)
        for y in range(height + 1):
            painter.drawLine(0, y * ts, width * ts, y * ts)

        if self._preview_points:
            painter.setPen(QPen(QColor(255, 215, 0), 2))
            if self.tool == "rectangle" and self._drag_start is not None and len(self._preview_points) == 4:
                points = [
                    QPointF(px * ts + ts / 2, py * ts + ts / 2)
                    for px, py in self._preview_points
                ]
                for i in range(4):
                    painter.drawLine(points[i], points[(i + 1) % 4])
            elif self.tool == "circle" and self._drag_start is not None and len(self._preview_points) == 2:
                x0, y0 = self._preview_points[0]
                x1, y1 = self._preview_points[1]
                radius_px = round(math.hypot(x1 - x0, y1 - y0)) * ts
                center = QPointF(x0 * ts + ts / 2, y0 * ts + ts / 2)
                painter.drawEllipse(center, radius_px, radius_px)
            else:
                points = [
                    QPointF(px * ts + ts / 2, py * ts + ts / 2)
                    for px, py in self._preview_points
                ]
                for i in range(len(points) - 1):
                    painter.drawLine(points[i], points[i + 1])
                if self._hover_cell is not None:
                    hx, hy = self._hover_cell
                    painter.drawLine(points[-1], QPointF(hx * ts + ts / 2, hy * ts + ts / 2))

        for (ex, ey) in self.events:
            is_selected = (ex, ey) == self.selected_event_cell
            fill_color = QColor(255, 196, 0, 110) if is_selected else QColor(80, 180, 255, 95)
            border_color = QColor(255, 230, 80) if is_selected else QColor(120, 210, 255)
            painter.fillRect(ex * ts + 2, ey * ts + 2, ts - 4, ts - 4, fill_color)
            painter.setPen(QPen(border_color, 2 if is_selected else 1))
            painter.drawRect(ex * ts + 2, ey * ts + 2, ts - 4, ts - 4)
            painter.drawText(ex * ts + 6, ey * ts + ts - 8, "E")
