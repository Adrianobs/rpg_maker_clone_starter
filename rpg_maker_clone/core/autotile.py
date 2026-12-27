"""Cálculo puro de bitmask e seleção automática de variantes para autotile simples."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from core.drawing_tools import EMPTY_TILE, CellChange, UndoRedoStack

# Bits ortogonais (cardinais)
BIT_NORTH = 1
BIT_EAST = 2
BIT_SOUTH = 4
BIT_WEST = 8

# Faixas de tile_id reservadas para cada terreno suportado (16 variantes: bitmask 0..15).
TERRAIN_BASE_TILE_IDS: dict[str, int] = {
    "grama": 0,
    "agua": 16,
    "estrada": 32,
}

TERRAIN_VARIANT_COUNT = 16


def get_terrain_for_tile(tile_id: int) -> str | None:
    """Retorna o nome do terreno suportado para um ``tile_id``, ou ``None``."""
    if tile_id < 0:
        return None
    for terrain, base_id in TERRAIN_BASE_TILE_IDS.items():
        if base_id <= tile_id < base_id + TERRAIN_VARIANT_COUNT:
            return terrain
    return None


def compute_neighbor_bitmask(
    grid: Sequence[Sequence[int]],
    x: int,
    y: int,
    terrain: str,
) -> int:
    """Calcula o bitmask ortogonal (N=1, E=2, S=4, W=8) para o ``terrain`` dado."""
    height = len(grid)
    width = len(grid[0]) if height else 0
    if not (0 <= x < width and 0 <= y < height):
        return 0

    def _matches(nx: int, ny: int) -> bool:
        if not (0 <= nx < width and 0 <= ny < height):
            return False
        return get_terrain_for_tile(grid[ny][nx]) == terrain

    mask = 0
    if _matches(x, y - 1):
        mask |= BIT_NORTH
    if _matches(x + 1, y):
        mask |= BIT_EAST
    if _matches(x, y + 1):
        mask |= BIT_SOUTH
    if _matches(x - 1, y):
        mask |= BIT_WEST
    return mask


def select_autotile_id(terrain: str, bitmask: int) -> int:
    """Mapeia ``terrain`` e ``bitmask`` (0..15) para o ``tile_id`` da variante."""
    if terrain not in TERRAIN_BASE_TILE_IDS:
        raise ValueError(f"Terreno de autotile não suportado: {terrain}")
    base_id = TERRAIN_BASE_TILE_IDS[terrain]
    return base_id + (bitmask & 0x0F)


def compute_autotile_for_cell(
    grid: Sequence[Sequence[int]],
    x: int,
    y: int,
    terrain: str | None = None,
) -> tuple[int, int] | None:
    """Calcula ``(bitmask, tile_id)`` para a célula informada, ou ``None`` se inválida."""
    height = len(grid)
    width = len(grid[0]) if height else 0
    if not (0 <= x < width and 0 <= y < height):
        return None

    target_terrain = terrain
    if target_terrain is None:
        current = grid[y][x]
        if current == EMPTY_TILE:
            return None
        target_terrain = get_terrain_for_tile(current)
    if target_terrain is None:
        return None

    mask = compute_neighbor_bitmask(grid, x, y, target_terrain)
    return mask, select_autotile_id(target_terrain, mask)


def apply_autotile_brush(
    map_data: dict[str, Any],
    layer_index: int,
    x: int,
    y: int,
    tile_id: int,
    history: UndoRedoStack | None = None,
) -> list[CellChange]:
    """Pinta uma célula e recalcula o autotile dela e de seus vizinhos ortogonais."""
    layers = map_data["camadas"]
    if not (0 <= layer_index < len(layers)):
        raise IndexError(f"Índice de camada inválido: {layer_index}")
    grid = layers[layer_index]["dados"]
    height = len(grid)
    width = len(grid[0]) if height else 0
    if not (0 <= x < width and 0 <= y < height):
        return []

    terrain = get_terrain_for_tile(tile_id)
    if terrain is None:
        old_val = grid[y][x]
        if old_val == tile_id:
            return []
        grid[y][x] = tile_id
        changes = [CellChange(layer_index, x, y, old_val, tile_id)]
        if history is not None:
            history.push(changes)
        return changes

    previous_values: dict[tuple[int, int], int] = {}
    affected_cells = [
        (cx, cy)
        for cx, cy in ((x, y), (x, y - 1), (x + 1, y), (x, y + 1), (x - 1, y))
        if 0 <= cx < width and 0 <= cy < height
    ]

    for cx, cy in affected_cells:
        previous_values[(cx, cy)] = grid[cy][cx]

    # Define temporariamente a célula pintada com o terreno escolhido para cálculo de vizinhos
    grid[y][x] = select_autotile_id(terrain, 0)

    new_values: dict[tuple[int, int], int] = {}
    for cx, cy in affected_cells:
        cell_terrain = terrain if (cx, cy) == (x, y) else get_terrain_for_tile(grid[cy][cx])
        if cell_terrain is None:
            continue
        mask = compute_neighbor_bitmask(grid, cx, cy, cell_terrain)
        new_values[(cx, cy)] = select_autotile_id(cell_terrain, mask)

    changes: list[CellChange] = []
    for (cx, cy), new_val in new_values.items():
        old_val = previous_values[(cx, cy)]
        grid[cy][cx] = new_val
        if old_val != new_val:
            changes.append(CellChange(layer_index, cx, cy, old_val, new_val))

    if history is not None:
        history.push(changes)
    return changes
