"""Ferramentas geométricas, preenchimento e histórico de desfazer/refazer em lote."""

from __future__ import annotations

from collections import deque
from collections.abc import Sequence
from copy import deepcopy
from dataclasses import dataclass
from typing import Any

EMPTY_TILE = -1
Point = tuple[int, int]


@dataclass(frozen=True)
class CellChange:
    """Representa a alteração de uma única célula em uma camada."""

    layer_index: int
    x: int
    y: int
    old_value: int
    new_value: int


@dataclass(frozen=True)
class CollisionChange:
    """Representa a alteração de uma única célula na matriz de colisão."""

    x: int
    y: int
    old_value: int
    new_value: int


@dataclass(frozen=True)
class MapSnapshotChange:
    """Representa uma transição completa de estado do mapa (ex.: redimensionamento)."""

    before: dict[str, Any]
    after: dict[str, Any]


BatchChange = CellChange | CollisionChange
HistoryEntry = list[BatchChange] | MapSnapshotChange


class UndoRedoStack:
    """Pilha de desfazer e refazer para operações em lote e snapshots de mapa."""

    def __init__(self, max_history: int | None = None) -> None:
        self._max_history = max_history
        self._undo_stack: list[HistoryEntry] = []
        self._redo_stack: list[HistoryEntry] = []

    @property
    def can_undo(self) -> bool:
        return bool(self._undo_stack)

    @property
    def can_redo(self) -> bool:
        return bool(self._redo_stack)

    def push(self, changes: Sequence[BatchChange]) -> None:
        """Registra um lote de alterações não vazio e limpa a pilha de refazer."""
        if not changes:
            return
        self._undo_stack.append(list(changes))
        if self._max_history is not None and len(self._undo_stack) > self._max_history:
            self._undo_stack.pop(0)
        self._redo_stack.clear()

    def push_snapshot(self, before: dict[str, Any], after: dict[str, Any]) -> None:
        """Registra um snapshot completo antes/depois (ex.: redimensionar mapa)."""
        if before == after:
            return
        self._undo_stack.append(
            MapSnapshotChange(before=deepcopy(before), after=deepcopy(after))
        )
        if self._max_history is not None and len(self._undo_stack) > self._max_history:
            self._undo_stack.pop(0)
        self._redo_stack.clear()

    def undo(self, map_data: dict[str, Any]) -> bool:
        """Desfaz o último lote de alterações ou snapshot na estrutura do mapa."""
        if not self._undo_stack:
            return False
        entry = self._undo_stack.pop()
        if isinstance(entry, MapSnapshotChange):
            map_data.clear()
            map_data.update(deepcopy(entry.before))
        else:
            for change in reversed(entry):
                if isinstance(change, CollisionChange):
                    col_grid = _get_collision_grid(map_data)
                    if 0 <= change.y < len(col_grid) and 0 <= change.x < len(col_grid[change.y]):
                        col_grid[change.y][change.x] = change.old_value
                else:
                    grid = _get_layer_grid(map_data, change.layer_index)
                    grid[change.y][change.x] = change.old_value
        self._redo_stack.append(entry)
        return True

    def redo(self, map_data: dict[str, Any]) -> bool:
        """Refaz o último lote ou snapshot desfeito na estrutura do mapa."""
        if not self._redo_stack:
            return False
        entry = self._redo_stack.pop()
        if isinstance(entry, MapSnapshotChange):
            map_data.clear()
            map_data.update(deepcopy(entry.after))
        else:
            for change in entry:
                if isinstance(change, CollisionChange):
                    col_grid = _get_collision_grid(map_data)
                    if 0 <= change.y < len(col_grid) and 0 <= change.x < len(col_grid[change.y]):
                        col_grid[change.y][change.x] = change.new_value
                else:
                    grid = _get_layer_grid(map_data, change.layer_index)
                    grid[change.y][change.x] = change.new_value
        self._undo_stack.append(entry)
        return True

    def clear(self) -> None:
        """Limpa as pilhas de desfazer e refazer."""
        self._undo_stack.clear()
        self._redo_stack.clear()


def _get_collision_grid(map_data: dict[str, Any]) -> list[list[int]]:
    width = int(map_data.get("largura", 0))
    height = int(map_data.get("altura", 0))
    matrix = map_data.get("colisao")
    if not isinstance(matrix, list):
        matrix = [[0 for _ in range(width)] for _ in range(height)]
        map_data["colisao"] = matrix
    return matrix


def _get_layer_grid(map_data: dict[str, Any], layer_index: int) -> list[list[int]]:
    layers = map_data["camadas"]
    if not (0 <= layer_index < len(layers)):
        raise IndexError(f"Índice de camada inválido: {layer_index}")
    return layers[layer_index]["dados"]


def _in_bounds(width: int, height: int, x: int, y: int) -> bool:
    return 0 <= x < width and 0 <= y < height


def _apply_cells(
    map_data: dict[str, Any],
    layer_index: int,
    cells: Sequence[Point],
    tile_id: int,
    history: UndoRedoStack | None = None,
) -> list[CellChange]:
    if tile_id < EMPTY_TILE:
        raise ValueError(f"ID de tile inválido: {tile_id}. Deve ser >= {EMPTY_TILE}.")
    grid = _get_layer_grid(map_data, layer_index)
    height = len(grid)
    width = len(grid[0]) if height else 0

    changes: list[CellChange] = []
    seen: set[Point] = set()
    for x, y in cells:
        if (x, y) in seen or not _in_bounds(width, height, x, y):
            continue
        seen.add((x, y))
        old_value = grid[y][x]
        if old_value != tile_id:
            grid[y][x] = tile_id
            changes.append(CellChange(layer_index, x, y, old_value, tile_id))

    if history is not None:
        history.push(changes)
    return changes


def bresenham_line(x0: int, y0: int, x1: int, y1: int) -> list[Point]:
    """Calcula a linha discreta contínua entre ``(x0, y0)`` e ``(x1, y1)``."""
    points: list[Point] = []
    dx = abs(x1 - x0)
    dy = abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx - dy

    x, y = x0, y0
    while True:
        points.append((x, y))
        if x == x1 and y == y1:
            break
        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            x += sx
        if e2 < dx:
            err += dx
            y += sy
    return points


_bresenham_line = bresenham_line


def _point_in_polygon(x: int, y: int, vertices: Sequence[Point]) -> bool:
    """Teste par-ímpar (ray casting) usando o centro da célula."""
    px = x + 0.5
    py = y + 0.5
    inside = False
    count = len(vertices)
    for i in range(count):
        x1, y1 = vertices[i]
        x2, y2 = vertices[(i + 1) % count]
        if (y1 + 0.5 > py) != (y2 + 0.5 > py):
            intersect_x = (x2 - x1) * (py - (y1 + 0.5)) / (y2 - y1) + (x1 + 0.5)
            if px < intersect_x:
                inside = not inside
    return inside


def apply_pencil(
    map_data: dict[str, Any],
    layer_index: int,
    x: int,
    y: int,
    tile_id: int,
    history: UndoRedoStack | None = None,
) -> list[CellChange]:
    """Desenha um único tile na camada ativa."""
    return _apply_cells(map_data, layer_index, [(x, y)], tile_id, history=history)


def apply_eraser(
    map_data: dict[str, Any],
    layer_index: int,
    x: int,
    y: int,
    history: UndoRedoStack | None = None,
) -> list[CellChange]:
    """Apaga um único tile na camada ativa (define como -1)."""
    return _apply_cells(map_data, layer_index, [(x, y)], EMPTY_TILE, history=history)


def apply_bucket(
    map_data: dict[str, Any],
    layer_index: int,
    start_x: int,
    start_y: int,
    tile_id: int,
    history: UndoRedoStack | None = None,
) -> list[CellChange]:
    """Preenche região contígua (4 direções) com o mesmo valor inicial.

    Quando ``tile_id`` é um autotile (``tile_id >= AUTOTILE_ID_BASE``), identifica
    toda a região conectada na matriz lógica, preenche em lote e só depois recalcula
    os bitmasks 8-vizinhos das células preenchidas e de seus vizinhos afetados,
    agrupando todas as alterações em uma única entrada no ``UndoRedoStack``.
    """
    from core.autotile import (
        apply_autotile_batch,
        get_terrain_index,
        is_autotile_id,
    )

    grid = _get_layer_grid(map_data, layer_index)
    height = len(grid)
    width = len(grid[0]) if height else 0
    if not _in_bounds(width, height, start_x, start_y):
        return []

    target_value = grid[start_y][start_x]
    filling_autotile = is_autotile_id(tile_id)
    target_terrain = get_terrain_index(target_value) if filling_autotile else None

    if filling_autotile:
        if target_terrain is not None and target_terrain == get_terrain_index(tile_id):
            return []
    elif target_value == tile_id:
        return []

    def _matches_target(value: int) -> bool:
        if target_terrain is not None:
            return get_terrain_index(value) == target_terrain
        return value == target_value

    visited: set[Point] = {(start_x, start_y)}
    queue: deque[Point] = deque([(start_x, start_y)])
    cells: list[Point] = []

    while queue:
        cx, cy = queue.popleft()
        cells.append((cx, cy))
        for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
            if (
                (nx, ny) not in visited
                and _in_bounds(width, height, nx, ny)
                and _matches_target(grid[ny][nx])
            ):
                visited.add((nx, ny))
                queue.append((nx, ny))

    if filling_autotile:
        return apply_autotile_batch(
            map_data,
            layer_index,
            cells,
            tile_id,
            history=history,
        )

    return _apply_cells(map_data, layer_index, cells, tile_id, history=history)


def rasterize_rectangle(
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    filled: bool = True,
) -> list[Point]:
    """Retorna as células rasterizadas de um retângulo preenchido ou apenas borda."""
    min_x, max_x = sorted((x0, x1))
    min_y, max_y = sorted((y0, y1))

    cells: list[Point] = []
    if filled:
        for y in range(min_y, max_y + 1):
            for x in range(min_x, max_x + 1):
                cells.append((x, y))
    else:
        for x in range(min_x, max_x + 1):
            cells.append((x, min_y))
            cells.append((x, max_y))
        for y in range(min_y + 1, max_y):
            cells.append((min_x, y))
            cells.append((max_x, y))
    return cells


def apply_rectangle(
    map_data: dict[str, Any],
    layer_index: int,
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    tile_id: int,
    filled: bool = True,
    history: UndoRedoStack | None = None,
) -> list[CellChange]:
    """Desenha um retângulo preenchido ou apenas a borda."""
    cells = rasterize_rectangle(x0, y0, x1, y1, filled=filled)
    return _apply_cells(map_data, layer_index, cells, tile_id, history=history)


def rasterize_circle(
    center_x: int,
    center_y: int,
    radius: int,
    filled: bool = True,
) -> list[Point]:
    """Retorna as células rasterizadas de um círculo preenchido ou apenas borda."""
    if radius < 0:
        raise ValueError("O raio do círculo deve ser >= 0.")

    cells: list[Point] = []
    if filled:
        r_sq = radius * radius
        for y in range(center_y - radius, center_y + radius + 1):
            for x in range(center_x - radius, center_x + radius + 1):
                if (x - center_x) ** 2 + (y - center_y) ** 2 <= r_sq:
                    cells.append((x, y))
    else:
        x = radius
        y = 0
        err = 1 - x
        while x >= y:
            cells.extend(
                [
                    (center_x + x, center_y + y),
                    (center_x + y, center_y + x),
                    (center_x - y, center_y + x),
                    (center_x - x, center_y + y),
                    (center_x - x, center_y - y),
                    (center_x - y, center_y - x),
                    (center_x + y, center_y - x),
                    (center_x + x, center_y - y),
                ]
            )
            y += 1
            if err < 0:
                err += 2 * y + 1
            else:
                x -= 1
                err += 2 * (y - x + 1)
    return cells


def apply_circle(
    map_data: dict[str, Any],
    layer_index: int,
    center_x: int,
    center_y: int,
    radius: int,
    tile_id: int,
    filled: bool = True,
    history: UndoRedoStack | None = None,
) -> list[CellChange]:
    """Desenha um círculo preenchido ou apenas a borda."""
    cells = rasterize_circle(center_x, center_y, radius, filled=filled)
    return _apply_cells(map_data, layer_index, cells, tile_id, history=history)


def rasterize_polygon(
    vertices: Sequence[Point],
    filled: bool = True,
) -> list[Point]:
    """Retorna as células rasterizadas de um polígono fechado."""
    if len(vertices) < 3:
        raise ValueError("Um polígono precisa de pelo menos 3 vértices.")

    cells: list[Point] = []
    count = len(vertices)
    for i in range(count):
        x0, y0 = vertices[i]
        x1, y1 = vertices[(i + 1) % count]
        cells.extend(_bresenham_line(x0, y0, x1, y1))

    if filled:
        xs = [vx for vx, _ in vertices]
        ys = [vy for _, vy in vertices]
        for y in range(min(ys), max(ys) + 1):
            for x in range(min(xs), max(xs) + 1):
                if _point_in_polygon(x, y, vertices):
                    cells.append((x, y))
    return cells


def apply_polygon(
    map_data: dict[str, Any],
    layer_index: int,
    vertices: Sequence[Point],
    tile_id: int,
    filled: bool = True,
    history: UndoRedoStack | None = None,
) -> list[CellChange]:
    """Desenha um polígono livre fechado a partir de uma lista de vértices."""
    cells = rasterize_polygon(vertices, filled=filled)
    return _apply_cells(map_data, layer_index, cells, tile_id, history=history)


def rasterize_triangle(
    p1: Point,
    p2: Point,
    p3: Point,
    filled: bool = True,
) -> list[Point]:
    """Retorna as células rasterizadas de um triângulo."""
    return rasterize_polygon([p1, p2, p3], filled=filled)


def apply_triangle(
    map_data: dict[str, Any],
    layer_index: int,
    p1: Point,
    p2: Point,
    p3: Point,
    tile_id: int,
    filled: bool = True,
    history: UndoRedoStack | None = None,
) -> list[CellChange]:
    """Desenha um triângulo a partir de 3 vértices."""
    return apply_polygon(
        map_data,
        layer_index,
        [p1, p2, p3],
        tile_id,
        filled=filled,
        history=history,
    )


def copy_region(
    map_data: dict[str, Any],
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    layer_indices: Sequence[int] | None = None,
) -> dict[str, Any]:
    """Recorta uma região retangular de uma ou mais camadas do mapa."""
    layers = map_data["camadas"]
    height = int(map_data.get("altura", 0))
    width = int(map_data.get("largura", 0))
    if height == 0 and layers:
        height = len(layers[0]["dados"])
    if width == 0 and layers and height > 0:
        width = len(layers[0]["dados"][0])

    min_x, max_x = sorted((x0, x1))
    min_y, max_y = sorted((y0, y1))

    clamped_min_x = max(0, min_x)
    clamped_max_x = min(width - 1, max_x)
    clamped_min_y = max(0, min_y)
    clamped_max_y = min(height - 1, max_y)

    if clamped_min_x > clamped_max_x or clamped_min_y > clamped_max_y:
        return {"width": 0, "height": 0, "layers": {}}

    selected_layers = (
        list(range(len(layers))) if layer_indices is None else list(layer_indices)
    )
    copied_layers: dict[int, list[list[int]]] = {}
    for layer_idx in selected_layers:
        if not (0 <= layer_idx < len(layers)):
            raise IndexError(f"Índice de camada inválido: {layer_idx}")
        grid = layers[layer_idx]["dados"]
        copied_layers[layer_idx] = [
            [grid[y][x] for x in range(clamped_min_x, clamped_max_x + 1)]
            for y in range(clamped_min_y, clamped_max_y + 1)
        ]

    return {
        "width": clamped_max_x - clamped_min_x + 1,
        "height": clamped_max_y - clamped_min_y + 1,
        "layers": copied_layers,
    }


def paste_region(
    map_data: dict[str, Any],
    region: dict[str, Any],
    dest_x: int,
    dest_y: int,
    locked_layers: set[int] | None = None,
    history: UndoRedoStack | None = None,
) -> list[CellChange]:
    """Cola uma região copiada em múltiplas camadas como uma única operação de histórico."""
    region_layers: dict[int, list[list[int]]] = region.get("layers", {})
    if not region_layers:
        return []

    layers = map_data["camadas"]
    locked = locked_layers or set()
    changes: list[CellChange] = []

    for layer_idx, rows in region_layers.items():
        if layer_idx in locked or not (0 <= layer_idx < len(layers)):
            continue
        grid = layers[layer_idx]["dados"]
        height = len(grid)
        width = len(grid[0]) if height else 0

        for dy, row in enumerate(rows):
            ty = dest_y + dy
            if not (0 <= ty < height):
                continue
            for dx, new_val in enumerate(row):
                tx = dest_x + dx
                if not (0 <= tx < width):
                    continue
                old_val = grid[ty][tx]
                if old_val != new_val:
                    grid[ty][tx] = new_val
                    changes.append(CellChange(layer_idx, tx, ty, old_val, new_val))

    if history is not None:
        history.push(changes)
    return changes
