"""Canvas de edição de mapa integrado às ferramentas de core/drawing_tools.py."""

from __future__ import annotations

import math
from collections.abc import Callable
from copy import deepcopy
from pathlib import Path
from typing import Any

from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QFocusEvent,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPen,
    QResizeEvent,
    QWheelEvent,
)
from PySide6.QtWidgets import QScrollArea, QWidget

from core.autotile import (
    apply_autotile_brush,
    compute_terrain_bitmask,
    get_terrain_index,
    is_autotile_id,
    make_autotile_id,
)
from core.collision import COLLISION_BLOCK_ALL, normalize_collision_code
from core.drawing_tools import (
    EMPTY_TILE,
    CellChange,
    CollisionChange,
    Point,
    UndoRedoStack,
    apply_bucket,
    apply_circle,
    apply_eraser,
    apply_pencil,
    apply_polygon,
    apply_rectangle,
    apply_triangle,
    bresenham_line,
    copy_region,
    paste_region,
)
from core.map_data import DEFAULT_LAYER_SPECS, DEFAULT_TILE_SIZE
from core.tileset import (
    DEFAULT_TILESET_ID,
    resolve_map_autotile_path,
    resolve_map_tileset_path,
)
from editor.collision_palette import paint_collision_overlay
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
    "select",
)

LayerLockCallback = Callable[[int], bool]
LayerVisibilityCallback = Callable[[int], bool]
LayerOpacityCallback = Callable[[int], float]


def create_empty_map(
    width: int = 16,
    height: int = 12,
    layer_count: int = 5,
    tile_size: int = DEFAULT_TILE_SIZE,
    tileset_id: str = DEFAULT_TILESET_ID,
) -> dict[str, Any]:
    """Cria uma estrutura de mapa vazia compatível com ``schemas/map.schema.json``."""
    camadas: list[dict[str, Any]] = []
    for i in range(layer_count):
        layer_name, vertical_pos = (
            DEFAULT_LAYER_SPECS[i]
            if i < len(DEFAULT_LAYER_SPECS)
            else (f"Camada {i + 1}", "acima_jogador")
        )
        camadas.append(
            {
                "indice": i,
                "nome": layer_name,
                "posicao_vertical": vertical_pos,
                "visivel": True,
                "opacidade": 1.0,
                "travada": False,
                "dados": [[EMPTY_TILE for _ in range(width)] for _ in range(height)],
            }
        )
    return {
        "id": "mapa_001",
        "nome": "Novo Mapa",
        "largura": width,
        "altura": height,
        "tamanho_tile": tile_size,
        "tileset_id": tileset_id,
        "camadas": camadas,
        "eventos": [],
        "colisao": [[0 for _ in range(width)] for _ in range(height)],
    }


class MapCanvas(QWidget):
    """Canvas interativo com suporte a ferramentas geométricas e desfazer/refazer."""

    map_changed = Signal()
    preview_changed = Signal(list)
    tool_changed = Signal(str)
    event_selected = Signal(dict)
    event_selection_cleared = Signal()
    event_context_menu_requested = Signal(int, int, object)
    event_mode_changed = Signal(bool)
    collision_mode_changed = Signal(bool)
    tile_picked = Signal(int)
    grid_visibility_changed = Signal(bool)
    zoom_changed = Signal(float)
    viewport_changed = Signal(QRectF)
    autotile_changed = Signal(bool)
    selection_changed = Signal(object)

    MIN_ZOOM = 0.25
    MAX_ZOOM = 4.0

    def __init__(
        self,
        map_data: dict[str, Any] | None = None,
        tile_size: int = DEFAULT_TILE_SIZE,
        is_layer_locked: LayerLockCallback | None = None,
        is_layer_visible: LayerVisibilityCallback | None = None,
        get_layer_opacity: LayerOpacityCallback | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.map_data: dict[str, Any] = (
            map_data if map_data is not None else create_empty_map(tile_size=tile_size)
        )
        if map_data is not None and "tamanho_tile" in self.map_data:
            self.tile_size = int(self.map_data["tamanho_tile"])
        else:
            self.tile_size = tile_size

        self.active_layer = 0
        self.active_tile_id = 1
        self.tool = "pencil"
        self.filled = True
        self.history = UndoRedoStack()
        self.event_mode = False
        self.collision_mode = False
        self.active_collision_code = COLLISION_BLOCK_ALL
        self.show_grid = True
        self.autotile_enabled = False
        self.zoom = 1.0
        self.pan_offset = QPointF(0.0, 0.0)
        self._space_held = False
        self._is_panning = False
        self._pan_last_pos = QPointF(0.0, 0.0)
        self.clipboard_region: dict[str, Any] | None = None
        self.selection_rect: tuple[int, int, int, int] | None = None
        self.events: dict[Point, dict[str, Any]] = {}
        self.selected_event_cell: Point | None = None
        self._load_events_from_map_data()

        self._is_layer_locked = is_layer_locked
        self._is_layer_visible = is_layer_visible
        self._get_layer_opacity = get_layer_opacity
        self.tileset_cache = QtTilesetCache(tile_size=self.tile_size)
        self._loaded_tileset_key: tuple[object, ...] | None = None
        self._reload_tileset_if_needed(force=True)

        self._drag_start: Point | None = None
        self._hover_cell: Point | None = None
        self._last_drag_cell: Point | None = None
        self._preview_points: list[Point] = []
        self._is_painting_pencil = False
        self._pencil_stroke_map: dict[tuple[int, int, int], tuple[int, int]] = {}
        self._pencil_stroke_seen: set[Point] = set()
        self._is_erasing = False
        self._eraser_stroke_changes: list[CellChange] = []
        self._eraser_stroke_seen: set[Point] = set()
        self._is_eraser_rect = False
        self._collision_stroke_map: dict[Point, tuple[int, int]] = {}

        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._update_minimum_size()

    def _map_pixel_size(self) -> QSize:
        width = max(1, int(self.map_data.get("largura", 16)))
        height = max(1, int(self.map_data.get("altura", 12)))
        scaled_ts = max(1, round(self.tile_size * self.zoom))
        return QSize(width * scaled_ts, height * scaled_ts)

    def sizeHint(self) -> QSize:
        """Retorna o tamanho ideal do canvas de acordo com o mapa e o zoom atual."""
        return self._map_pixel_size()

    def _update_minimum_size(self) -> None:
        target = self._map_pixel_size()
        self.setMinimumSize(target)
        self.resize(target)
        self.updateGeometry()

    def _resolve_tileset_path(self) -> Path:
        return resolve_map_tileset_path(self.map_data)

    def _resolve_autotile_path(self) -> Path:
        return resolve_map_autotile_path(self.map_data)

    def _current_tileset_key(self) -> tuple[object, ...]:
        return (
            self.map_data.get("tileset_id"),
            self.map_data.get("tileset_path"),
            self.map_data.get("autotile_id"),
            self.map_data.get("autotile_path"),
            self.tile_size,
        )

    def _reload_tileset_if_needed(self, *, force: bool = False) -> None:
        key = self._current_tileset_key()
        if force or key != self._loaded_tileset_key:
            self.tileset_cache.load(self._resolve_tileset_path(), tile_size=self.tile_size)
            self.tileset_cache.load_autotile(
                self._resolve_autotile_path(), tile_size=self.tile_size
            )
            self._loaded_tileset_key = key

    def _find_scroll_area(self) -> QScrollArea | None:
        parent = self.parentWidget()
        while parent is not None:
            if isinstance(parent, QScrollArea):
                return parent
            parent = parent.parentWidget()
        return None

    def get_viewport_rect(self) -> QRectF:
        """Retorna o retângulo normalizado (0..1) da área visível atual do canvas."""
        width_px = max(1.0, int(self.map_data.get("largura", 1)) * self.tile_size * self.zoom)
        height_px = max(1.0, int(self.map_data.get("altura", 1)) * self.tile_size * self.zoom)

        scroll = self._find_scroll_area()
        if scroll is not None:
            vp = scroll.viewport()
            vis_w = float(vp.width()) if vp.width() > 0 else float(self.width())
            vis_h = float(vp.height()) if vp.height() > 0 else float(self.height())
            scroll_x = float(scroll.horizontalScrollBar().value())
            scroll_y = float(scroll.verticalScrollBar().value())
        else:
            vis_w = float(self.width())
            vis_h = float(self.height())
            scroll_x = 0.0
            scroll_y = 0.0

        vx = max(0.0, min(1.0, (scroll_x - self.pan_offset.x()) / width_px))
        vy = max(0.0, min(1.0, (scroll_y - self.pan_offset.y()) / height_px))
        vw = min(1.0 - vx, max(0.05, min(1.0, vis_w / width_px)))
        vh = min(1.0 - vy, max(0.05, min(1.0, vis_h / height_px)))
        return QRectF(vx, vy, max(0.05, vw), max(0.05, vh))

    def emit_viewport_changed(self) -> None:
        """Emite o retângulo de viewport normalizado atual para o minimapa."""
        self.viewport_changed.emit(self.get_viewport_rect())

    def set_map_data(
        self,
        new_map_data: dict[str, Any],
        *,
        record_history: bool = False,
    ) -> None:
        """Atualiza ``self.map_data`` in-place sincronizando geometria, eventos e histórico."""
        before_snapshot = deepcopy(self.map_data) if record_history else None
        incoming = deepcopy(new_map_data)
        if record_history and before_snapshot is not None:
            self.history.push_snapshot(before_snapshot, incoming)
        self.map_data.clear()
        self.map_data.update(incoming)
        self._resync_after_map_mutation()

    def _resync_after_map_mutation(self) -> None:
        if "tamanho_tile" in self.map_data:
            self.tile_size = int(self.map_data["tamanho_tile"])
        self._reload_tileset_if_needed()

        layers = self.map_data.get("camadas", [])
        if layers and not (0 <= self.active_layer < len(layers)):
            self.active_layer = 0

        self._load_events_from_map_data()
        if self.selected_event_cell is not None:
            if self.selected_event_cell in self.events:
                self.event_selected.emit(deepcopy(self.events[self.selected_event_cell]))
            else:
                self.selected_event_cell = None
                self.event_selection_cleared.emit()

        width = max(1, int(self.map_data.get("largura", 1)))
        height = max(1, int(self.map_data.get("altura", 1)))
        if self.selection_rect is not None:
            x0, y0, x1, y1 = self.selection_rect
            if x0 >= width or y0 >= height:
                self.selection_rect = None
            else:
                self.selection_rect = (
                    max(0, min(width - 1, x0)),
                    max(0, min(height - 1, y0)),
                    max(0, min(width - 1, x1)),
                    max(0, min(height - 1, y1)),
                )
            self.selection_changed.emit(self.selection_rect)

        max_pan_x = width * self.tile_size * self.zoom
        max_pan_y = height * self.tile_size * self.zoom
        clamped_px = max(-max_pan_x + self.tile_size, min(max_pan_x, self.pan_offset.x()))
        clamped_py = max(-max_pan_y + self.tile_size, min(max_pan_y, self.pan_offset.y()))
        self.pan_offset = QPointF(clamped_px, clamped_py)

        self._drag_start = None
        self._last_drag_cell = None
        self._clear_pencil_stroke()
        self._clear_eraser_stroke()
        self._collision_stroke_map.clear()
        if self._preview_points:
            self._preview_points.clear()
            self.preview_changed.emit([])

        self._update_minimum_size()
        self.map_changed.emit()
        self.emit_viewport_changed()
        self.update()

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

    def set_space_held(self, held: bool) -> None:
        """Define o estado do modificador Espaço para navegação (pan)."""
        self._space_held = bool(held)
        if not self._space_held:
            self._is_panning = False

    def pick_tile_at(self, gx: int, gy: int) -> int | None:
        """Copia o tile na camada ativa ou na primeira camada visível não vazia."""
        layers = self.map_data.get("camadas", [])
        if 0 <= self.active_layer < len(layers):
            layer_visible = (
                self._is_layer_visible(self.active_layer)
                if self._is_layer_visible is not None
                else bool(layers[self.active_layer].get("visivel", True))
            )
            if layer_visible:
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
            if not bool(layers[layer_idx].get("visivel", True)):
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
        for idx, raw_layer in enumerate(self.map_data.get("camadas", [])):
            if bool(raw_layer.get("travada", False)):
                locked_layers.add(idx)
            if self._is_layer_locked is not None and self._is_layer_locked(idx):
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

    def copy_selection(self) -> dict[str, Any] | None:
        """Copia a região retangular atualmente selecionada no canvas."""
        if self.selection_rect is None:
            return None
        x0, y0, x1, y1 = self.selection_rect
        return self.copy_region_to_clipboard(x0, y0, x1, y1)

    def paste_selection(self, dest: Point | None = None) -> list[CellChange]:
        """Cola o conteúdo da área de transferência no canto superior esquerdo da seleção atual."""
        if dest is not None:
            target = dest
        elif self.selection_rect is not None:
            target = (self.selection_rect[0], self.selection_rect[1])
        elif self._hover_cell is not None:
            target = self._hover_cell
        else:
            target = (0, 0)
        return self.paste_clipboard_at(target[0], target[1])

    @property
    def preview_points(self) -> list[Point]:
        """Retorna cópia dos pontos atualmente em pré-visualização."""
        return list(self._preview_points)

    def _record_pencil_changes(self, changes: list[CellChange]) -> None:
        for ch in changes:
            key = (ch.layer_index, ch.x, ch.y)
            if key in self._pencil_stroke_map:
                first_old, _ = self._pencil_stroke_map[key]
                self._pencil_stroke_map[key] = (first_old, ch.new_value)
            else:
                self._pencil_stroke_map[key] = (ch.old_value, ch.new_value)

    def _record_collision_change(self, change: CollisionChange | None) -> bool:
        if change is None:
            return False
        key = (change.x, change.y)
        if key in self._collision_stroke_map:
            first_old, _ = self._collision_stroke_map[key]
            self._collision_stroke_map[key] = (first_old, change.new_value)
        else:
            self._collision_stroke_map[key] = (change.old_value, change.new_value)
        return True

    def _clear_pencil_stroke(self) -> None:
        """Limpa o estado transitório do traço contínuo do pincel."""
        self._is_painting_pencil = False
        self._last_drag_cell = None
        self._pencil_stroke_map.clear()
        self._pencil_stroke_seen.clear()

    def _clear_eraser_stroke(self) -> None:
        """Limpa o estado transitório do traço contínuo e do retângulo da borracha."""
        self._is_erasing = False
        self._is_eraser_rect = False
        self._last_drag_cell = None
        self._eraser_stroke_changes.clear()
        self._eraser_stroke_seen.clear()

    def _update_shape_preview(self, end_cell: Point | None) -> None:
        """Atualiza os pontos de pré-visualização para formas e seleção retangular."""
        if self._drag_start is None or end_cell is None:
            self._preview_points.clear()
            self.preview_changed.emit([])
            return
        x0, y0 = self._drag_start
        x1, y1 = end_cell
        if (
            self.tool in ("rectangle", "select")
            or (self.tool == "eraser" and self._is_eraser_rect)
        ):
            min_x, max_x = sorted((x0, x1))
            min_y, max_y = sorted((y0, y1))
            self._preview_points = [
                (min_x, min_y),
                (max_x, min_y),
                (max_x, max_y),
                (min_x, max_y),
            ]
            if self.tool == "select":
                self.selection_rect = (min_x, min_y, max_x, max_y)
                self.selection_changed.emit(self.selection_rect)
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
        self._collision_stroke_map.clear()
        self._preview_points.clear()
        self.preview_changed.emit([])
        self.tool_changed.emit(tool)
        self.update()

    def _clear_selected_event(self) -> None:
        if self.selected_event_cell is not None:
            self.selected_event_cell = None
            self.event_selection_cleared.emit()

    def set_active_layer(self, layer_index: int) -> None:
        """Define a camada ativa para edição."""
        self.active_layer = layer_index
        self._clear_selected_event()
        self._drag_start = None
        self._clear_pencil_stroke()
        self._clear_eraser_stroke()
        self._collision_stroke_map.clear()
        self._preview_points.clear()
        self.preview_changed.emit([])
        self.update()

    def set_tileset_path(self, path: object) -> bool:
        """Carrega o PNG de tileset usado ao renderizar as camadas do canvas."""
        loaded = self.tileset_cache.load(path, tile_size=self.tile_size)  # type: ignore[arg-type]
        self._loaded_tileset_key = self._current_tileset_key()
        self.update()
        return loaded

    def set_autotile_path(self, path: object) -> bool:
        """Carrega o PNG de folha de autotile usado ao renderizar as camadas do canvas."""
        loaded = self.tileset_cache.load_autotile(path, tile_size=self.tile_size)  # type: ignore[arg-type]
        self._loaded_tileset_key = self._current_tileset_key()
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
        if not self.event_mode:
            self._clear_selected_event()
        self._drag_start = None
        self._clear_pencil_stroke()
        self._clear_eraser_stroke()
        self._collision_stroke_map.clear()
        self._preview_points.clear()
        self.preview_changed.emit([])
        self.event_mode_changed.emit(self.event_mode)
        self.update()

    def set_collision_mode(self, enabled: bool) -> None:
        """Ativa ou desativa o modo de edição visual da matriz de colisão."""
        self.collision_mode = bool(enabled)
        if self.collision_mode and self.event_mode:
            self.event_mode = False
            self._clear_selected_event()
            self.event_mode_changed.emit(False)
        self._drag_start = None
        self._clear_pencil_stroke()
        self._clear_eraser_stroke()
        self._collision_stroke_map.clear()
        self._preview_points.clear()
        self.preview_changed.emit([])
        self.collision_mode_changed.emit(self.collision_mode)
        self.update()

    def set_active_collision_code(self, code: int) -> None:
        """Define o código de colisão direcional/nível usado ao pintar no modo Colisão."""
        self.active_collision_code = normalize_collision_code(code)

    def _ensure_collision_matrix(self) -> list[list[int]]:
        """Garante que `map_data['colisao']` exista com dimensões `altura x largura`."""
        width = max(0, int(self.map_data.get("largura", 0)))
        height = max(0, int(self.map_data.get("altura", 0)))
        matrix = self.map_data.get("colisao")
        if (
            not isinstance(matrix, list)
            or len(matrix) != height
            or any(not isinstance(row, list) or len(row) != width for row in matrix)
        ):
            normalized = [[0 for _ in range(width)] for _ in range(height)]
            if isinstance(matrix, list):
                for y in range(min(height, len(matrix))):
                    old_row = matrix[y]
                    if not isinstance(old_row, list):
                        continue
                    for x in range(min(width, len(old_row))):
                        normalized[y][x] = normalize_collision_code(old_row[x])
            self.map_data["colisao"] = normalized
            return normalized
        return matrix

    def _set_collision_cell(self, gx: int, gy: int, value: int) -> CollisionChange | None:
        matrix = self._ensure_collision_matrix()
        if (
            0 <= gy < len(matrix)
            and 0 <= gx < len(matrix[gy])
            and matrix[gy][gx] != value
        ):
            old_val = matrix[gy][gx]
            matrix[gy][gx] = value
            return CollisionChange(gx, gy, old_val, value)
        return None

    def _apply_collision_rect(
        self,
        x0: int,
        y0: int,
        x1: int,
        y1: int,
        value: int,
    ) -> list[CollisionChange]:
        matrix = self._ensure_collision_matrix()
        min_x, max_x = sorted((x0, x1))
        min_y, max_y = sorted((y0, y1))
        changes: list[CollisionChange] = []
        for y in range(max(0, min_y), min(len(matrix), max_y + 1)):
            for x in range(max(0, min_x), min(len(matrix[y]), max_x + 1)):
                if matrix[y][x] != value:
                    old_val = matrix[y][x]
                    matrix[y][x] = value
                    changes.append(CollisionChange(x, y, old_val, value))
        return changes

    def _event_cell(self, event_data: dict[str, Any]) -> Point | None:
        pos = event_data.get("position")
        if not isinstance(pos, (list, tuple)) or len(pos) < 2:
            return None
        return (int(pos[0]), int(pos[1]))

    def _load_events_from_map_data(self) -> None:
        """Carrega eventos existentes de ``map_data['eventos']`` indexados por célula."""
        self.events.clear()
        width = int(self.map_data.get("largura", 0))
        height = int(self.map_data.get("altura", 0))
        for raw_event in self.map_data.get("eventos", []):
            if not isinstance(raw_event, dict):
                continue
            cell = self._event_cell(raw_event)
            if cell is None:
                continue
            if width > 0 and height > 0 and not (0 <= cell[0] < width and 0 <= cell[1] < height):
                continue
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
        """Atualiza os dados do evento selecionado sem sobrescrever outros eventos."""
        cell = self._event_cell(event_data)
        if cell is None:
            return

        old_cell = self.selected_event_cell
        if old_cell is None and cell not in self.events:
            return

        width = int(self.map_data.get("largura", 0))
        height = int(self.map_data.get("altura", 0))
        if width > 0 and height > 0 and not (0 <= cell[0] < width and 0 <= cell[1] < height):
            if old_cell is not None and old_cell in self.events:
                reverted = deepcopy(event_data)
                reverted["position"] = [old_cell[0], old_cell[1]]
                self.events[old_cell] = reverted
                self._sync_event_in_map_data(old_cell, old_cell, reverted)
                self.event_selected.emit(deepcopy(reverted))
            return

        if old_cell is not None and cell != old_cell and cell in self.events:
            # Impede destruir outro evento que já ocupe a célula destino
            reverted = deepcopy(event_data)
            reverted["position"] = [old_cell[0], old_cell[1]]
            self.events[old_cell] = reverted
            self._sync_event_in_map_data(old_cell, old_cell, reverted)
            self.event_selected.emit(deepcopy(reverted))
            self.map_changed.emit()
            self.update()
            return

        if old_cell is not None and old_cell != cell:
            self.events.pop(old_cell, None)
        self.selected_event_cell = cell
        self.events[cell] = deepcopy(event_data)
        self._sync_event_in_map_data(old_cell, cell, event_data)
        self.map_changed.emit()
        self.update()

    def _layer_is_locked(self) -> bool:
        layers = self.map_data.get("camadas", [])
        if 0 <= self.active_layer < len(layers) and bool(
            layers[self.active_layer].get("travada", False)
        ):
            return True
        if self._is_layer_locked is None:
            return False
        return bool(self._is_layer_locked(self.active_layer))

    def cell_from_pos(self, pos: QPointF) -> Point | None:
        """Converte uma posição de widget em coordenadas de célula ``(gx, gy)``."""
        effective_ts = self.tile_size * self.zoom
        if effective_ts <= 0:
            return None
        gx = math.floor((pos.x() - self.pan_offset.x()) / effective_ts)
        gy = math.floor((pos.y() - self.pan_offset.y()) / effective_ts)
        width = int(self.map_data.get("largura", 0))
        height = int(self.map_data.get("altura", 0))
        if 0 <= gx < width and 0 <= gy < height:
            return (gx, gy)
        return None

    def clamped_cell_from_pos(self, pos: QPointF) -> Point | None:
        """Converte posição de widget limitando às bordas ``(0..largura-1, 0..altura-1)``."""
        effective_ts = self.tile_size * self.zoom
        width = int(self.map_data.get("largura", 0))
        height = int(self.map_data.get("altura", 0))
        if effective_ts <= 0 or width <= 0 or height <= 0:
            return None
        raw_gx = math.floor((pos.x() - self.pan_offset.x()) / effective_ts)
        raw_gy = math.floor((pos.y() - self.pan_offset.y()) / effective_ts)
        return (
            max(0, min(width - 1, raw_gx)),
            max(0, min(height - 1, raw_gy)),
        )

    def undo(self) -> bool:
        """Desfaz a última operação concluída (incluindo colisão e redimensionamento)."""
        if self.history.undo(self.map_data):
            self._resync_after_map_mutation()
            return True
        return False

    def redo(self) -> bool:
        """Refaz a última operação desfeita (incluindo colisão e redimensionamento)."""
        if self.history.redo(self.map_data):
            self._resync_after_map_mutation()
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

    def _apply_autotile_rectangle(
        self,
        x0: int,
        y0: int,
        x1: int,
        y1: int,
    ) -> list[CellChange]:
        """Preenche um retângulo recalculando bitmasks isolados por terreno em lote único."""
        layers = self.map_data.get("camadas", [])
        if not (0 <= self.active_layer < len(layers)):
            return []
        grid = layers[self.active_layer]["dados"]
        height = len(grid)
        width = len(grid[0]) if height else 0
        if width <= 0 or height <= 0:
            return []

        tile_id = self.active_tile_id
        if not is_autotile_id(tile_id):
            return apply_rectangle(
                self.map_data,
                self.active_layer,
                x0,
                y0,
                x1,
                y1,
                tile_id,
                filled=self.filled,
                history=self.history,
            )

        min_x, max_x = sorted((x0, x1))
        min_y, max_y = sorted((y0, y1))
        rect_cells: list[Point] = []
        if self.filled:
            for y in range(max(0, min_y), min(height, max_y + 1)):
                for x in range(max(0, min_x), min(width, max_x + 1)):
                    rect_cells.append((x, y))
        else:
            seen_border: set[Point] = set()
            for x in range(max(0, min_x), min(width, max_x + 1)):
                for y in (min_y, max_y):
                    if 0 <= y < height and (x, y) not in seen_border:
                        seen_border.add((x, y))
                        rect_cells.append((x, y))
            for y in range(max(0, min_y + 1), min(height, max_y)):
                for x in (min_x, max_x):
                    if 0 <= x < width and (x, y) not in seen_border:
                        seen_border.add((x, y))
                        rect_cells.append((x, y))

        if not rect_cells:
            return []

        rect_set = set(rect_cells)
        affected_seen: set[Point] = set()
        affected_cells: list[Point] = []
        for cx, cy in rect_cells:
            for nx, ny in ((cx, cy), (cx, cy - 1), (cx + 1, cy), (cx, cy + 1), (cx - 1, cy)):
                if 0 <= nx < width and 0 <= ny < height and (nx, ny) not in affected_seen:
                    affected_seen.add((nx, ny))
                    affected_cells.append((nx, ny))

        previous_values = {(cx, cy): grid[cy][cx] for cx, cy in affected_cells}
        new_values: dict[Point, int] = {}

        target_idx = get_terrain_index(tile_id)
        assert target_idx is not None
        for cx, cy in rect_cells:
            grid[cy][cx] = make_autotile_id(target_idx, 0)
        for cx, cy in affected_cells:
            c_idx = target_idx if (cx, cy) in rect_set else get_terrain_index(grid[cy][cx])
            if c_idx is None:
                continue
            mask = compute_terrain_bitmask(grid, cx, cy, c_idx)
            new_values[(cx, cy)] = make_autotile_id(c_idx, mask)

        changes: list[CellChange] = []
        for (cx, cy), new_val in new_values.items():
            old_val = previous_values[(cx, cy)]
            grid[cy][cx] = new_val
            if old_val != new_val:
                changes.append(CellChange(self.active_layer, cx, cy, old_val, new_val))

        if changes:
            self.history.push(changes)
        return changes

    def _paint_single_pencil_cell(self, gx: int, gy: int) -> list[CellChange]:
        if self.autotile_enabled and is_autotile_id(self.active_tile_id):
            return apply_autotile_brush(
                self.map_data,
                self.active_layer,
                gx,
                gy,
                self.active_tile_id,
                history=None,
            )
        return apply_pencil(
            self.map_data,
            self.active_layer,
            gx,
            gy,
            self.active_tile_id,
            history=None,
        )

    def keyPressEvent(self, event: QKeyEvent) -> None:
        """Controla o modificador Espaço para pan e Delete para remover evento selecionado."""
        if event.key() == Qt.Key.Key_Space and not event.isAutoRepeat():
            self._space_held = True
        elif (
            event.key() == Qt.Key.Key_Delete
            and event.modifiers() == Qt.KeyboardModifier.NoModifier
            and self.event_mode
            and self.selected_event_cell is not None
        ):
            self.delete_selected_event()
            event.accept()
            return
        super().keyPressEvent(event)

    def keyReleaseEvent(self, event: QKeyEvent) -> None:
        """Libera o modificador Espaço para pan."""
        if event.key() == Qt.Key.Key_Space and not event.isAutoRepeat():
            self._space_held = False
            self._is_panning = False
        super().keyReleaseEvent(event)

    def focusOutEvent(self, event: QFocusEvent) -> None:
        """Garante que o estado de Espaço/pan não fique preso ao perder foco."""
        self._space_held = False
        self._is_panning = False
        super().focusOutEvent(event)

    def leaveEvent(self, event: QEvent) -> None:
        """Limpa célula sob o cursor ao sair do canvas sem arraste ativo."""
        if self._drag_start is None and not self._is_painting_pencil and not self._is_erasing:
            self._hover_cell = None
            self.update()
        super().leaveEvent(event)

    def resizeEvent(self, event: QResizeEvent) -> None:
        """Atualiza o retângulo de viewport do minimapa ao redimensionar o widget."""
        super().resizeEvent(event)
        self.emit_viewport_changed()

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
        """Processa clique do mouse conforme a ferramenta ativa ou o modo ativo."""
        self.setFocus(Qt.FocusReason.MouseFocusReason)

        # Pan com botão do meio ou Espaço + botão esquerdo
        if event.button() == Qt.MouseButton.MiddleButton or (
            event.button() == Qt.MouseButton.LeftButton and self._space_held
        ):
            self._is_panning = True
            self._pan_last_pos = event.position()
            return

        # Menu de contexto no modo eventos com botão direito
        if event.button() == Qt.MouseButton.RightButton and self.event_mode:
            cell = self.cell_from_pos(event.position())
            if cell is not None:
                self.event_context_menu_requested.emit(
                    cell[0], cell[1], event.globalPosition().toPoint()
                )
            event.accept()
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
        self._hover_cell = cell

        if self.event_mode:
            if cell in self.events:
                self.selected_event_cell = cell
                self.event_selected.emit(deepcopy(self.events[cell]))
            else:
                self.selected_event_cell = None
                self.event_selection_cleared.emit()
            self.update()
            return

        if self.collision_mode:
            if self.tool == "pencil":
                self._is_painting_pencil = True
                self._last_drag_cell = cell
                self._collision_stroke_map.clear()
                if self._record_collision_change(
                    self._set_collision_cell(gx, gy, self.active_collision_code)
                ):
                    self.map_changed.emit()
            elif self.tool == "eraser":
                if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                    self._is_eraser_rect = True
                    self._drag_start = cell
                    self._update_shape_preview(cell)
                else:
                    self._is_erasing = True
                    self._last_drag_cell = cell
                    self._collision_stroke_map.clear()
                    if self._record_collision_change(self._set_collision_cell(gx, gy, 0)):
                        self.map_changed.emit()
            elif self.tool == "rectangle":
                self._drag_start = cell
                self._update_shape_preview(cell)
            self.update()
            return

        if self.tool == "select":
            self._drag_start = cell
            self.selection_rect = (gx, gy, gx, gy)
            self.selection_changed.emit(self.selection_rect)
            self._update_shape_preview(cell)
            self.update()
            return

        if self._layer_is_locked():
            return

        if self.tool == "pencil":
            self._is_painting_pencil = True
            self._last_drag_cell = cell
            self._pencil_stroke_map.clear()
            self._pencil_stroke_seen = {cell}
            changes = self._paint_single_pencil_cell(gx, gy)
            if changes:
                self._record_pencil_changes(changes)
                self.map_changed.emit()
        elif self.tool == "eraser":
            if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                self._is_eraser_rect = True
                self._drag_start = cell
                self._update_shape_preview(cell)
            else:
                self._is_erasing = True
                self._last_drag_cell = cell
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
        """Atualiza a célula sob o cursor, pan, traço contínuo ou pré-visualização."""
        if self._is_panning:
            delta = event.position() - self._pan_last_pos
            self._pan_last_pos = event.position()
            self.set_pan_offset(self.pan_offset + delta)
            return

        self._hover_cell = self.cell_from_pos(event.position())

        if self._is_painting_pencil:
            if self.collision_mode:
                if self._hover_cell is not None:
                    line_cells = (
                        bresenham_line(
                            self._last_drag_cell[0],
                            self._last_drag_cell[1],
                            self._hover_cell[0],
                            self._hover_cell[1],
                        )
                        if self._last_drag_cell is not None
                        else [self._hover_cell]
                    )
                    self._last_drag_cell = self._hover_cell
                    changed_any = False
                    for cx, cy in line_cells:
                        if self._record_collision_change(
                            self._set_collision_cell(cx, cy, self.active_collision_code)
                        ):
                            changed_any = True
                    if changed_any:
                        self.map_changed.emit()
                        self.update()
                return

            if self._layer_is_locked():
                self._clear_pencil_stroke()
                return

            if self._hover_cell is not None:
                line_cells = (
                    bresenham_line(
                        self._last_drag_cell[0],
                        self._last_drag_cell[1],
                        self._hover_cell[0],
                        self._hover_cell[1],
                    )
                    if self._last_drag_cell is not None
                    else [self._hover_cell]
                )
                self._last_drag_cell = self._hover_cell
                changed_any = False
                for cx, cy in line_cells:
                    if (cx, cy) in self._pencil_stroke_seen:
                        continue
                    self._pencil_stroke_seen.add((cx, cy))
                    changes = self._paint_single_pencil_cell(cx, cy)
                    if changes:
                        self._record_pencil_changes(changes)
                        changed_any = True
                if changed_any:
                    self.map_changed.emit()
                    self.update()
            return

        if self._is_erasing:
            if self.collision_mode:
                if self._hover_cell is not None:
                    line_cells = (
                        bresenham_line(
                            self._last_drag_cell[0],
                            self._last_drag_cell[1],
                            self._hover_cell[0],
                            self._hover_cell[1],
                        )
                        if self._last_drag_cell is not None
                        else [self._hover_cell]
                    )
                    self._last_drag_cell = self._hover_cell
                    changed_any = False
                    for cx, cy in line_cells:
                        if self._record_collision_change(self._set_collision_cell(cx, cy, 0)):
                            changed_any = True
                    if changed_any:
                        self.map_changed.emit()
                        self.update()
                return

            if self._layer_is_locked():
                self._clear_eraser_stroke()
                return

            if self._hover_cell is not None:
                line_cells = (
                    bresenham_line(
                        self._last_drag_cell[0],
                        self._last_drag_cell[1],
                        self._hover_cell[0],
                        self._hover_cell[1],
                    )
                    if self._last_drag_cell is not None
                    else [self._hover_cell]
                )
                self._last_drag_cell = self._hover_cell
                changed_any = False
                for cx, cy in line_cells:
                    if (cx, cy) in self._eraser_stroke_seen:
                        continue
                    self._eraser_stroke_seen.add((cx, cy))
                    changes = apply_eraser(
                        self.map_data,
                        self.active_layer,
                        cx,
                        cy,
                        history=None,
                    )
                    if changes:
                        self._eraser_stroke_changes.extend(changes)
                        changed_any = True
                if changed_any:
                    self.map_changed.emit()
                    self.update()
            return

        if self._drag_start is not None and (
            self.tool in ("rectangle", "circle", "select")
            or (self.tool == "eraser" and self._is_eraser_rect)
        ):
            clamped = self.clamped_cell_from_pos(event.position())
            self._update_shape_preview(clamped)
            self.update()
            return

        if self._preview_points or self._drag_start is not None:
            self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        """Conclui pan, traço contínuo, seleção ou ferramentas geométricas."""
        if self._is_panning and event.button() in (
            Qt.MouseButton.MiddleButton,
            Qt.MouseButton.LeftButton,
        ):
            self._is_panning = False
            return
        if event.button() != Qt.MouseButton.LeftButton:
            return

        if self._is_painting_pencil:
            if self.collision_mode:
                col_batch = [
                    CollisionChange(x, y, old_v, new_v)
                    for (x, y), (old_v, new_v) in self._collision_stroke_map.items()
                    if old_v != new_v
                ]
                if col_batch:
                    self.history.push(col_batch)
                self._collision_stroke_map.clear()
            else:
                tile_batch = [
                    CellChange(layer_idx, x, y, old_v, new_v)
                    for (layer_idx, x, y), (old_v, new_v) in self._pencil_stroke_map.items()
                    if old_v != new_v
                ]
                if tile_batch:
                    self.history.push(tile_batch)
            self._clear_pencil_stroke()
            self.update()
            return

        if self._is_erasing:
            if self.collision_mode:
                col_batch = [
                    CollisionChange(x, y, old_v, new_v)
                    for (x, y), (old_v, new_v) in self._collision_stroke_map.items()
                    if old_v != new_v
                ]
                if col_batch:
                    self.history.push(col_batch)
                self._collision_stroke_map.clear()
            elif self._eraser_stroke_changes:
                self.history.push(self._eraser_stroke_changes)
            self._clear_eraser_stroke()
            self.update()
            return

        if self.collision_mode:
            if self._drag_start is not None and (
                self.tool == "rectangle"
                or (self.tool == "eraser" and self._is_eraser_rect)
            ):
                end_cell = self.clamped_cell_from_pos(event.position())
                start_cell = self._drag_start
                is_eraser_rect = self._is_eraser_rect
                self._drag_start = None
                self._is_eraser_rect = False
                self._preview_points.clear()
                self.preview_changed.emit([])
                if end_cell is not None:
                    target_val = 0 if is_eraser_rect else self.active_collision_code
                    col_changes = self._apply_collision_rect(
                        start_cell[0],
                        start_cell[1],
                        end_cell[0],
                        end_cell[1],
                        target_val,
                    )
                    if col_changes:
                        self.history.push(col_changes)
                        self.map_changed.emit()
                self.update()
            return

        if self.tool == "select" and self._drag_start is not None:
            end_cell = self.clamped_cell_from_pos(event.position())
            start_cell = self._drag_start
            self._drag_start = None
            self._preview_points.clear()
            self.preview_changed.emit([])
            if end_cell is not None:
                min_x, max_x = sorted((start_cell[0], end_cell[0]))
                min_y, max_y = sorted((start_cell[1], end_cell[1]))
                self.selection_rect = (min_x, min_y, max_x, max_y)
                self.selection_changed.emit(self.selection_rect)
            self.update()
            return

        if self._drag_start is None or self._layer_is_locked():
            if self._drag_start is not None and self._preview_points:
                self._preview_points.clear()
                self.preview_changed.emit([])
            self._drag_start = None
            self._is_eraser_rect = False
            return

        end_cell = self.clamped_cell_from_pos(event.position())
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
        changes: list[CellChange] = []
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
            if self.autotile_enabled:
                changes = self._apply_autotile_rectangle(x0, y0, x1, y1)
            else:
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

    def _generate_unique_event_id(self, base_id: str) -> str:
        existing_ids = {
            str(ev.get("id", "")) for ev in self.events.values() if isinstance(ev, dict)
        }
        if base_id not in existing_ids:
            return base_id
        suffix = 1
        while f"{base_id}_{suffix}" in existing_ids:
            suffix += 1
        return f"{base_id}_{suffix}"

    def create_event_at(self, gx: int, gy: int) -> dict[str, Any] | None:
        """Cria um novo evento com ID único na célula indicada e o seleciona."""
        width = int(self.map_data.get("largura", 0))
        height = int(self.map_data.get("altura", 0))
        if width > 0 and height > 0 and not (0 <= gx < width and 0 <= gy < height):
            return None
        cell = (gx, gy)
        if cell in self.events:
            self.selected_event_cell = cell
            self.event_selected.emit(deepcopy(self.events[cell]))
            self.update()
            return deepcopy(self.events[cell])
        event_id = self._generate_unique_event_id(f"event_{gx}_{gy}")
        new_event = default_event(event_id=event_id, x=gx, y=gy)
        self.events[cell] = new_event
        self._sync_event_in_map_data(None, cell, new_event)
        self.selected_event_cell = cell
        self.event_selected.emit(deepcopy(new_event))
        self.map_changed.emit()
        self.update()
        return deepcopy(new_event)

    def delete_event_at(self, gx: int, gy: int) -> bool:
        """Remove o evento na célula indicada, limpa seleção se aplicável e sincroniza."""
        cell = (gx, gy)
        if cell not in self.events:
            return False
        self.events.pop(cell, None)
        eventos = self.map_data.get("eventos", [])
        self.map_data["eventos"] = [
            ev
            for ev in eventos
            if not (isinstance(ev, dict) and self._event_cell(ev) == cell)
        ]
        if self.selected_event_cell == cell:
            self.selected_event_cell = None
            self.event_selection_cleared.emit()
        self.map_changed.emit()
        self.update()
        return True

    def delete_selected_event(self) -> bool:
        """Remove o evento atualmente selecionado no canvas."""
        if self.selected_event_cell is None:
            return False
        gx, gy = self.selected_event_cell
        return self.delete_event_at(gx, gy)

    def find_free_adjacent_cell(self, gx: int, gy: int) -> Point | None:
        """Retorna a primeira célula adjacente livre ou a primeira célula livre do mapa."""
        width = int(self.map_data.get("largura", 0))
        height = int(self.map_data.get("altura", 0))
        if width <= 0 or height <= 0:
            return None
        for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            nx, ny = gx + dx, gy + dy
            if 0 <= nx < width and 0 <= ny < height and (nx, ny) not in self.events:
                return (nx, ny)
        for y in range(height):
            for x in range(width):
                if (x, y) not in self.events:
                    return (x, y)
        return None

    def paste_event_at(
        self,
        gx: int,
        gy: int,
        event_data: dict[str, Any],
    ) -> dict[str, Any] | None:
        """Cola uma cópia profunda do evento na célula indicada com um novo ID único."""
        width = int(self.map_data.get("largura", 0))
        height = int(self.map_data.get("altura", 0))
        if width > 0 and height > 0 and not (0 <= gx < width and 0 <= gy < height):
            return None
        cell = (gx, gy)
        new_event = deepcopy(event_data)
        base_id = str(new_event.get("id") or f"event_{gx}_{gy}")
        new_event["id"] = self._generate_unique_event_id(base_id)
        new_event["position"] = [gx, gy]
        self.events[cell] = new_event
        self._sync_event_in_map_data(None, cell, new_event)
        self.selected_event_cell = cell
        self.event_selected.emit(deepcopy(new_event))
        self.map_changed.emit()
        self.update()
        return deepcopy(new_event)

    def duplicate_event_at(self, gx: int, gy: int) -> dict[str, Any] | None:
        """Duplica o evento na célula indicada para a primeira célula livre adjacente."""
        source = self.events.get((gx, gy))
        if source is None:
            return None
        target = self.find_free_adjacent_cell(gx, gy)
        if target is None:
            return None
        return self.paste_event_at(target[0], target[1], source)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        """Fecha o polígono livre ou cria um evento em célula vazia no modo eventos."""
        if event.button() == Qt.MouseButton.LeftButton:
            if self.event_mode:
                cell = self.cell_from_pos(event.position())
                if cell is not None and cell not in self.events:
                    self.create_event_at(cell[0], cell[1])
                event.accept()
                return
            if self.tool == "polygon":
                self.finish_polygon()

    def paintEvent(self, _event: Any) -> None:
        """Renderiza a grade, as camadas visíveis, seleção, colisão e pré-visualização."""
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(22, 25, 30))
        painter.translate(self.pan_offset)
        painter.scale(self.zoom, self.zoom)
        width = int(self.map_data.get("largura", 0))
        height = int(self.map_data.get("altura", 0))
        ts = self.tile_size

        painter.fillRect(0, 0, width * ts, height * ts, QColor(34, 38, 44))

        for layer_index, layer in enumerate(self.map_data.get("camadas", [])):
            if not bool(layer.get("visivel", True)):
                continue
            if self._is_layer_visible is not None and not self._is_layer_visible(layer_index):
                continue
            opacity = (
                self._get_layer_opacity(layer_index)
                if self._get_layer_opacity is not None
                else float(layer.get("opacidade", 1.0))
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

        if self.selection_rect is not None and not self.event_mode and not self.collision_mode:
            sx0, sy0, sx1, sy1 = self.selection_rect
            sel_rect = QRectF(
                sx0 * ts,
                sy0 * ts,
                (sx1 - sx0 + 1) * ts,
                (sy1 - sy0 + 1) * ts,
            )
            painter.fillRect(sel_rect, QColor(70, 200, 255, 45))
            sel_pen = QPen(QColor(90, 220, 255), 2, Qt.PenStyle.DashLine)
            painter.setPen(sel_pen)
            painter.drawRect(sel_rect)

        if self._preview_points:
            if (
                (
                    self.tool in ("rectangle", "select")
                    or (self.tool == "eraser" and self._is_eraser_rect)
                )
                and self._drag_start is not None
                and len(self._preview_points) == 4
            ):
                xs = [px for px, _ in self._preview_points]
                ys = [py for _, py in self._preview_points]
                min_x, max_x = min(xs), max(xs)
                min_y, max_y = min(ys), max(ys)
                box = QRectF(
                    min_x * ts,
                    min_y * ts,
                    (max_x - min_x + 1) * ts,
                    (max_y - min_y + 1) * ts,
                )
                is_erase_box = self.tool == "eraser" and self._is_eraser_rect
                fill = QColor(235, 70, 70, 60) if is_erase_box else QColor(255, 215, 0, 50)
                border = QColor(255, 95, 95) if is_erase_box else QColor(255, 215, 0)
                painter.fillRect(box, fill)
                painter.setPen(QPen(border, 2))
                painter.drawRect(box)
            elif (
                self.tool == "circle"
                and self._drag_start is not None
                and len(self._preview_points) == 2
            ):
                painter.setPen(QPen(QColor(255, 215, 0), 2))
                x0, y0 = self._preview_points[0]
                x1, y1 = self._preview_points[1]
                radius_px = max(ts * 0.5, round(math.hypot(x1 - x0, y1 - y0)) * ts)
                center = QPointF(x0 * ts + ts / 2, y0 * ts + ts / 2)
                painter.drawEllipse(center, radius_px, radius_px)
            else:
                painter.setPen(QPen(QColor(255, 215, 0), 2))
                points = [
                    QPointF(px * ts + ts / 2, py * ts + ts / 2)
                    for px, py in self._preview_points
                ]
                for i in range(len(points) - 1):
                    painter.drawLine(points[i], points[i + 1])
                if self._hover_cell is not None:
                    hx, hy = self._hover_cell
                    painter.drawLine(
                        points[-1],
                        QPointF(hx * ts + ts / 2, hy * ts + ts / 2),
                    )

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
            for cy, row in enumerate(matrix):
                if not isinstance(row, list):
                    continue
                for cx, cell_val in enumerate(row):
                    code = normalize_collision_code(cell_val)
                    if code != 0:
                        paint_collision_overlay(
                            painter,
                            QRectF(cx * ts, cy * ts, ts, ts),
                            code,
                        )
