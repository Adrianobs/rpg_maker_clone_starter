"""Ferramentas geométricas, preenchimento e histórico de desfazer/refazer em lote."""

from __future__ import annotations

from collections import deque
from collections.abc import Sequence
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


class UndoRedoStack:
    """Pilha de desfazer e refazer para operações em lote."""

    def __init__(self, max_history: int | None = None) -> None:
        self._max_history = max_history
        self._undo_stack: list[list[CellChange]] = []
        self._redo_stack: list[list[CellChange]] = []

    @property
    def can_undo(self) -> bool:
        return bool(self._undo_stack)

    @property
    def can_redo(self) -> bool:
        return bool(self._redo_stack)

    def push(self, changes: Sequence[CellChange]) -> None:
        """Registra um lote de alterações não vazio e limpa a pilha de refazer."""
        if not changes:
            return
        self._undo_stack.append(list(changes))
        if self._max_history is not None and len(self._undo_stack) > self._max_history:
            self._undo_stack.pop(0)
        self._redo_stack.clear()

    def undo(self, map_data: dict[str, Any]) -> bool:
        """Desfaz o último lote de alterações na matriz do mapa."""
        if not self._undo_stack:
            return False
        batch = self._undo_stack.pop()
        for change in reversed(batch):
            grid = _get_layer_grid(map_data, change.layer_index)
            grid[change.y][change.x] = change.old_value
        self._redo_stack.append(batch)
        return True

    def redo(self, map_data: dict[str, Any]) -> bool:
        """Refaz o último lote desfeito na matriz do mapa."""
        if not self._redo_stack:
            return False
        batch = self._redo_stack.pop()
        for change in batch:
            grid = _get_layer_grid(map_data, change.layer_index)
            grid[change.y][change.x] = change.new_value
        self._undo_stack.append(batch)
        return True

    def clear(self) -> None:
        """Limpa as pilhas de desfazer e refazer."""
        self._undo_stack.clear()
        self._redo_stack.clear()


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


def _bresenham_line(x0: int, y0: int, x1: int, y1: int) -> list[Point]:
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
    """Preenche região contígua (4 direções) com o mesmo valor inicial."""
    grid = _get_layer_grid(map_data, layer_index)
    height = len(grid)
    width = len(grid[0]) if height else 0
    if not _in_bounds(width, height, start_x, start_y):
        return []

    target_value = grid[start_y][start_x]
    if target_value == tile_id:
        return []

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
                and grid[ny][nx] == target_value
            ):
                visited.add((nx, ny))
                queue.append((nx, ny))

    return _apply_cells(map_data, layer_index, cells, tile_id, history=history)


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

    return _apply_cells(map_data, layer_index, cells, tile_id, history=history)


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

    return _apply_cells(map_data, layer_index, cells, tile_id, history=history)


def apply_polygon(
    map_data: dict[str, Any],
    layer_index: int,
    vertices: Sequence[Point],
    tile_id: int,
    filled: bool = True,
    history: UndoRedoStack | None = None,
) -> list[CellChange]:
    """Desenha um polígono livre fechado a partir de uma lista de vértices."""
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

    return _apply_cells(map_data, layer_index, cells, tile_id, history=history)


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
