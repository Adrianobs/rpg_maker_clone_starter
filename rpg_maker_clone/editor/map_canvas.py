"""Canvas de edição de mapa integrado às ferramentas de core/drawing_tools.py."""

from __future__ import annotations

import math
from collections.abc import Callable
from copy import deepcopy
from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QKeyEvent, QMouseEvent, QPainter, QPen, QWheelEvent
from PySide6.QtWidgets import QWidget

from core.autotile import apply_autotile_brush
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
    copy_region,
    paste_region,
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
        "colisao": [[0 for _ in range(width)] for _ in range(height)],
    }


class MapCanvas(QWidget):
    """Canvas interativo com suporte a ferramentas geométricas e desfazer/refazer."""

    map_changed = Signal()
    preview_changed = Signal(list)
    tool_changed = Signal(str)
    event_selected = Signal(dict)
    event_mode_changed = Signal(bool)
    collision_mode_changed = Signal(bool)
    tile_picked = Signal(int)
    grid_visibility_changed = Signal(bool)
    zoom_changed = Signal(float)
    viewport_changed = Signal(QRectF)
    autotile_changed = Signal(bool)

    MIN_ZOOM = 0.25
    MAX_ZOOM = 4.0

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
        self.collision_mode = False
        self.show_grid = True
        self.autotile_enabled = False
        self.zoom = 1.0
        self.pan_offset = QPointF(0.0, 0.0)
        self._space_held = False
        self._is_panning = False
        self._pan_last_pos = QPointF(0.0, 0.0)
        self.clipboard_region: dict[str, Any] | None = None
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
        self._is_erasing = False
        self._eraser_stroke_changes: list[CellChange] = []
        self._eraser_stroke_seen: set[Point] = set()
        self._is_eraser_rect = False

        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._update_minimum_size()

    def _update_minimum_size(self) -> None:
        width = int(self.map_data.get("largura", 16))
        height = int(self.map_data.get("altura", 12))
        scaled_ts = max(1, round(self.tile_size * self.zoom))
        self.setMinimumSize(width * scaled_ts, height * scaled_ts)

    def get_viewport_rect(self) -> QRectF:
        """Retorna o retângulo normalizado (0..1) da área visível atual do canvas."""
        width_px = max(1.0, int(self.map_data.get("largura", 1)) * self.tile_size * self.zoom)
        height_px = max(1.0, int(self.map_data.get("altura", 1)) * self.tile_size * self.zoom)
        vx = max(0.0, -self.pan_offset.x() / width_px)
        vy = max(0.0, -self.pan_offset.y() / height_px)
        vw = min(1.0, max(0.05, self.width() / width_px))
        vh = min(1.0, max(0.05, self.height() / height_px))
        return QRectF(vx, vy, vw, vh)

    def emit_viewport_changed(self) -> None:
        """Emite o retângulo de viewport normalizado atual para o minimapa."""
        self.viewport_changed.emit(self.get_viewport_rect())

    def set_show_grid(self, visible: bool) -> None:
        """Define se a grade de tiles é exibida no canvas."""
        new_val = bool(visible)
        if self.show_grid != new_val:
            self.show_grid = new_val
            self.grid_visibility_changed.emit(self.show_grid)
            self.update()

    def toggle_grid(self) -> bool:
        """Alterna a visibilidade da grade e retorna o novo estado."""
        self.set_show_grid(not self.show_grid)
        return self.show_grid

    def set_autotile_enabled(self, enabled: bool) -> None:
        """Ativa ou desativa o modo opcional de autotile ao pintar."""
        new_val = bool(enabled)
        if self.autotile_enabled != new_val:
            self.autotile_enabled = new_val
            self.autotile_changed.emit(self.autotile_enabled)

    def set_zoom(self, zoom: float) -> float:
        """Ajusta o fator de zoom respeitando os limites seguros."""
        clamped = max(self.MIN_ZOOM, min(self.MAX_ZOOM, float(zoom)))
        if clamped != self.zoom:
            self.zoom = clamped
            self._update_minimum_size()
            self.zoom_changed.emit(self.zoom)
            self.emit_viewport_changed()
            self.update()
        return self.zoom

    def set_pan_offset(self, offset: QPointF) -> None:
        """Atualiza o deslocamento de pan e notifica o minimapa."""
        self.pan_offset = QPointF(offset)
        self.emit_viewport_changed()
        self.update()

    def pick_tile_at(self, gx: int, gy: int) -> int | None:
        """Copia o tile na camada ativa ou na primeira camada visível não vazia."""
        layers = self.map_data.get("camadas", [])
        if 0 <= self.active_layer < len(layers):
            grid = layers[self.active_layer].get("dados", [])
            if 0 <= gy < len(grid) and 0 <= gx < len(grid[gy]):
                tile_id = grid[gy][gx]
                if tile_id != EMPTY_TILE:
                    self.active_tile_id = tile_id
                    self.tile_picked.emit(tile_id)
                    return tile_id

        for layer_idx in range(len(layers) - 1, -1, -1):
            if self._is_layer_visible is not None and not self._is_layer_visible(layer_idx):
                continue
            grid = layers[layer_idx].get("dados", [])
            if 0 <= gy < len(grid) and 0 <= gx < len(grid[gy]):
                tile_id = grid[gy][gx]
                if tile_id != EMPTY_TILE:
                    self.active_tile_id = tile_id
                    self.tile_picked.emit(tile_id)
                    return tile_id
        return None

    def copy_region_to_clipboard(
        self,
        x0: int,
        y0: int,
        x1: int,
        y1: int,
        layer_indices: list[int] | None = None,
    ) -> dict[str, Any]:
        """Recorta uma região retangular de múltiplas camadas para a área de transferência."""
        region = copy_region(self.map_data, x0, y0, x1, y1, layer_indices=layer_indices)
        self.clipboard_region = region
        return region

    def paste_clipboard_at(self, dest_x: int, dest_y: int) -> list[CellChange]:
        """Cola a região copiada na posição indicada como uma única entrada de histórico."""
        if not self.clipboard_region:
            return []
        locked_layers: set[int] = set()
        if self._is_layer_locked is not None:
            for idx in range(len(self.map_data.get("camadas", []))):
                if self._is_layer_locked(idx):
                    locked_layers.add(idx)
        changes = paste_region(
            self.map_data,
            self.clipboard_region,
            dest_x,
            dest_y,
            locked_layers=locked_layers,
            history=self.history,
        )
        if changes:
            self.map_changed.emit()
            self.update()
        return changes

    @property
    def preview_points(self) -> list[Point]:
        """Retorna cópia dos pontos atualmente em pré-visualização."""
        return list(self._preview_points)

    def _clear_pencil_stroke(self) -> None:
        """Limpa o estado transitório do traço contínuo do pincel."""
        self._is_painting_pencil = False
        self._pencil_stroke_changes.clear()
        self._pencil_stroke_seen.clear()

    def _clear_eraser_stroke(self) -> None:
        """Limpa o estado transitório do traço contínuo e do retângulo da borracha."""
        self._is_erasing = False
        self._is_eraser_rect = False
        self._eraser_stroke_changes.clear()
        self._eraser_stroke_seen.clear()

    def _update_shape_preview(self, end_cell: Point | None) -> None:
        """Atualiza os pontos de pré-visualização para retângulo, círculo e borracha retangular."""
        if self._drag_start is None or end_cell is None:
            self._preview_points.clear()
            self.preview_changed.emit([])
            return
        x0, y0 = self._drag_start
        x1, y1 = end_cell
        if self.tool == "rectangle" or (self.tool == "eraser" and self._is_eraser_rect):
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
        self._clear_eraser_stroke()
        self._preview_points.clear()
        self.preview_changed.emit([])
        self.tool_changed.emit(tool)
        self.update()

    def set_active_layer(self, layer_index: int) -> None:
        """Define a camada ativa para edição."""
        self.active_layer = layer_index
        self._drag_start = None
        self._clear_pencil_stroke()
        self._clear_eraser_stroke()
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
        if self.event_mode and self.collision_mode:
            self.collision_mode = False
            self.collision_mode_changed.emit(False)
        self._drag_start = None
        self._clear_pencil_stroke()
        self._clear_eraser_stroke()
        self._preview_points.clear()
        self.preview_changed.emit([])
        self.event_mode_changed.emit(self.event_mode)
        self.update()

    def set_collision_mode(self, enabled: bool) -> None:
        """Ativa ou desativa o modo de edição visual da matriz de colisão."""
        self.collision_mode = bool(enabled)
        if self.collision_mode and self.event_mode:
            self.event_mode = False
            self.event_mode_changed.emit(False)
        self._drag_start = None
        self._clear_pencil_stroke()
        self._clear_eraser_stroke()
        self._preview_points.clear()
        self.preview_changed.emit([])
        self.collision_mode_changed.emit(self.collision_mode)
        self.update()

    def _ensure_collision_matrix(self) -> list[list[int]]:
        """Garante que `map_data['colisao']` exista com dimensões `altura x largura`."""
        width = int(self.map_data.get("largura", 0))
        height = int(self.map_data.get("altura", 0))
        matrix = self.map_data.get("colisao")
        if not isinstance(matrix, list) or len(matrix) != height:
            matrix = [[0 for _ in range(width)] for _ in range(height)]
            self.map_data["colisao"] = matrix
        return matrix

    def _set_collision_cell(self, gx: int, gy: int, value: int) -> bool:
        matrix = self._ensure_collision_matrix()
        if (
            0 <= gy < len(matrix)
            and 0 <= gx < len(matrix[gy])
            and matrix[gy][gx] != value
        ):
            matrix[gy][gx] = value
            return True
        return False

    def _apply_collision_rect(self, x0: int, y0: int, x1: int, y1: int, value: int) -> bool:
        matrix = self._ensure_collision_matrix()
        min_x, max_x = sorted((x0, x1))
        min_y, max_y = sorted((y0, y1))
        changed = False
        for y in range(max(0, min_y), min(len(matrix), max_y + 1)):
            for x in range(max(0, min_x), min(len(matrix[y]), max_x + 1)):
                if matrix[y][x] != value:
                    matrix[y][x] = value
                    changed = True
        return changed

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
        effective_ts = self.tile_size * self.zoom
        if effective_ts <= 0:
            return None
        gx = int((pos.x() - self.pan_offset.x()) // effective_ts)
        gy = int((pos.y() - self.pan_offset.y()) // effective_ts)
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

    def keyPressEvent(self, event: QKeyEvent) -> None:
        """Controla o modificador Espaço para pan."""
        if event.key() == Qt.Key.Key_Space and not event.isAutoRepeat():
            self._space_held = True
        super().keyPressEvent(event)

    def keyReleaseEvent(self, event: QKeyEvent) -> None:
        """Libera o modificador Espaço para pan."""
        if event.key() == Qt.Key.Key_Space and not event.isAutoRepeat():
            self._space_held = False
            self._is_panning = False
        super().keyReleaseEvent(event)

    def wheelEvent(self, event: QWheelEvent) -> None:
        """Suporta zoom via Ctrl + roda do mouse com limites seguros."""
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            delta_y = event.angleDelta().y()
            if delta_y > 0:
                self.set_zoom(self.zoom * 1.15)
            elif delta_y < 0:
                self.set_zoom(self.zoom / 1.15)
            event.accept()
            return
        super().wheelEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        """Processa clique do mouse conforme a ferramenta ativa ou o modo de eventos."""
        # Pan com botão do meio ou Espaço + botão esquerdo
        if event.button() == Qt.MouseButton.MiddleButton or (
            event.button() == Qt.MouseButton.LeftButton and self._space_held
        ):
            self._is_panning = True
            self._pan_last_pos = event.position()
            return

        # Conta-gotas com botão direito ou Alt + clique esquerdo
        if event.button() == Qt.MouseButton.RightButton or (
            event.button() == Qt.MouseButton.LeftButton
            and bool(event.modifiers() & Qt.KeyboardModifier.AltModifier)
        ):
            cell = self.cell_from_pos(event.position())
            if cell is not None:
                self.pick_tile_at(cell[0], cell[1])
            return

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

        if self.collision_mode:
            if self.tool == "pencil":
                self._is_painting_pencil = True
                if self._set_collision_cell(gx, gy, 1):
                    self.map_changed.emit()
            elif self.tool == "eraser":
                self._is_painting_pencil = True
                if self._set_collision_cell(gx, gy, 0):
                    self.map_changed.emit()
            elif self.tool == "rectangle":
                self._drag_start = cell
                self._hover_cell = cell
                self._update_shape_preview(cell)
            self.update()
            return

        if self._layer_is_locked():
            return

        if self.tool == "pencil":
            self._is_painting_pencil = True
            self._pencil_stroke_changes.clear()
            self._pencil_stroke_seen = {cell}
            if self.autotile_enabled:
                changes = apply_autotile_brush(
                    self.map_data,
                    self.active_layer,
                    gx,
                    gy,
                    self.active_tile_id,
                    history=None,
                )
            else:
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
            if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                self._is_eraser_rect = True
                self._drag_start = cell
                self._hover_cell = cell
                self._update_shape_preview(cell)
            else:
                self._is_erasing = True
                self._eraser_stroke_changes.clear()
                self._eraser_stroke_seen = {cell}
                changes = apply_eraser(
                    self.map_data,
                    self.active_layer,
                    gx,
                    gy,
                    history=None,
                )
                if changes:
                    self._eraser_stroke_changes.extend(changes)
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
        """Atualiza a célula sob o cursor, pan, traço do pincel ou pré-visualização."""
        if self._is_panning:
            delta = event.position() - self._pan_last_pos
            self._pan_last_pos = event.position()
            self.set_pan_offset(self.pan_offset + delta)
            return
        self._hover_cell = self.cell_from_pos(event.position())
        if self._is_painting_pencil:
            if self.collision_mode:
                if self._hover_cell is not None:
                    gx, gy = self._hover_cell
                    value = 0 if self.tool == "eraser" else 1
                    if self._set_collision_cell(gx, gy, value):
                        self.map_changed.emit()
                        self.update()
                return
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
        if self._is_erasing:
            if self._layer_is_locked():
                self._clear_eraser_stroke()
                return
            if self._hover_cell is not None and self._hover_cell not in self._eraser_stroke_seen:
                self._eraser_stroke_seen.add(self._hover_cell)
                gx, gy = self._hover_cell
                changes = apply_eraser(
                    self.map_data,
                    self.active_layer,
                    gx,
                    gy,
                    history=None,
                )
                if changes:
                    self._eraser_stroke_changes.extend(changes)
                    self.map_changed.emit()
                    self.update()
            return
        if self._drag_start is not None and (
            self.tool in ("rectangle", "circle")
            or (self.tool == "eraser" and self._is_eraser_rect)
        ):
            self._update_shape_preview(self._hover_cell)
            self.update()
            return
        if self._preview_points or self._drag_start is not None:
            self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        """Conclui pan, traço do pincel ou ferramentas de arraste (retângulo e círculo)."""
        if self._is_panning and event.button() in (
            Qt.MouseButton.MiddleButton,
            Qt.MouseButton.LeftButton,
        ):
            self._is_panning = False
            return
        if event.button() != Qt.MouseButton.LeftButton:
            return
        if self._is_painting_pencil:
            if not self.collision_mode and self._pencil_stroke_changes:
                self.history.push(self._pencil_stroke_changes)
            self._clear_pencil_stroke()
            self.update()
            return
        if self._is_erasing:
            if not self.collision_mode and self._eraser_stroke_changes:
                self.history.push(self._eraser_stroke_changes)
            self._clear_eraser_stroke()
            self.update()
            return
        if self.collision_mode:
            if self._drag_start is not None and self.tool == "rectangle":
                end_cell = self.cell_from_pos(event.position())
                start_cell = self._drag_start
                self._drag_start = None
                self._preview_points.clear()
                self.preview_changed.emit([])
                if end_cell is not None and self._apply_collision_rect(
                    start_cell[0], start_cell[1], end_cell[0], end_cell[1], 1
                ):
                    self.map_changed.emit()
                self.update()
            return
        if self._drag_start is None or self._layer_is_locked():
            if self._drag_start is not None and self._preview_points:
                self._preview_points.clear()
                self.preview_changed.emit([])
            self._drag_start = None
            self._is_eraser_rect = False
            return

        end_cell = self.cell_from_pos(event.position())
        start_cell = self._drag_start
        is_eraser_rect = self._is_eraser_rect
        self._drag_start = None
        self._is_eraser_rect = False
        self._preview_points.clear()
        self.preview_changed.emit([])
        if end_cell is None:
            self.update()
            return

        x0, y0 = start_cell
        x1, y1 = end_cell
        changes = []
        if self.tool == "eraser" and is_eraser_rect:
            changes = apply_rectangle(
                self.map_data,
                self.active_layer,
                x0,
                y0,
                x1,
                y1,
                EMPTY_TILE,
                filled=True,
                history=self.history,
            )
        elif self.tool == "rectangle":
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
        painter.translate(self.pan_offset)
        painter.scale(self.zoom, self.zoom)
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
        if self.show_grid:
            painter.setPen(QPen(QColor(65, 72, 82), 1))
            for x in range(width + 1):
                painter.drawLine(x * ts, 0, x * ts, height * ts)
            for y in range(height + 1):
                painter.drawLine(0, y * ts, width * ts, y * ts)

        if self._preview_points:
            painter.setPen(QPen(QColor(255, 215, 0), 2))
            if (
                (self.tool == "rectangle" or (self.tool == "eraser" and self._is_eraser_rect))
                and self._drag_start is not None
                and len(self._preview_points) == 4
            ):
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

        if self.collision_mode:
            matrix = self.map_data.get("colisao", [])
            overlay = QColor(220, 40, 40, 120)
            border = QColor(255, 90, 90, 200)
            painter.setPen(QPen(border, 1))
            for cy, row in enumerate(matrix):
                for cx, cell_val in enumerate(row):
                    if cell_val == 1:
                        painter.fillRect(cx * ts, cy * ts, ts, ts, overlay)
                        painter.drawRect(cx * ts, cy * ts, ts, ts)
