"""Testes unitários para o cálculo puro de autotile em core/autotile.py."""

from __future__ import annotations

from core.autotile import (
    BIT_EAST,
    BIT_NORTH,
    BIT_SOUTH,
    BIT_WEST,
    TERRAIN_BASE_TILE_IDS,
    apply_autotile_brush,
    compute_autotile_for_cell,
    compute_neighbor_bitmask,
    get_terrain_for_tile,
    select_autotile_id,
)
from core.drawing_tools import EMPTY_TILE, UndoRedoStack


def _make_map(width: int = 5, height: int = 5) -> dict:
    return {
        "largura": width,
        "altura": height,
        "camadas": [
            {
                "nome": "Chão",
                "dados": [[EMPTY_TILE for _ in range(width)] for _ in range(height)],
            }
        ],
        "eventos": [],
        "colisao": [[0 for _ in range(width)] for _ in range(height)],
    }


def test_bitmask_isolated_and_surrounded_tiles() -> None:
    map_data = _make_map(3, 3)
    grid = map_data["camadas"][0]["dados"]

    # Tile isolado de grama no centro
    grid[1][1] = TERRAIN_BASE_TILE_IDS["grama"]
    isolated_mask = compute_neighbor_bitmask(grid, 1, 1, "grama")
    assert isolated_mask == 0

    # Cercar nas 4 direções ortogonais
    grid[0][1] = TERRAIN_BASE_TILE_IDS["grama"]  # N
    grid[1][2] = TERRAIN_BASE_TILE_IDS["grama"]  # E
    grid[2][1] = TERRAIN_BASE_TILE_IDS["grama"]  # S
    grid[1][0] = TERRAIN_BASE_TILE_IDS["grama"]  # W
    surrounded_mask = compute_neighbor_bitmask(grid, 1, 1, "grama")
    assert surrounded_mask == (BIT_NORTH | BIT_EAST | BIT_SOUTH | BIT_WEST)
    assert isolated_mask != surrounded_mask

    assert select_autotile_id("grama", isolated_mask) != select_autotile_id(
        "grama", surrounded_mask
    )


def test_terrain_detection_and_compute_autotile_for_cell() -> None:
    assert get_terrain_for_tile(EMPTY_TILE) is None
    assert get_terrain_for_tile(TERRAIN_BASE_TILE_IDS["grama"]) == "grama"
    assert get_terrain_for_tile(TERRAIN_BASE_TILE_IDS["agua"]) == "agua"
    assert get_terrain_for_tile(TERRAIN_BASE_TILE_IDS["estrada"]) == "estrada"

    map_data = _make_map(3, 3)
    grid = map_data["camadas"][0]["dados"]
    grid[1][1] = TERRAIN_BASE_TILE_IDS["agua"]
    result = compute_autotile_for_cell(grid, 1, 1)
    assert result == (0, TERRAIN_BASE_TILE_IDS["agua"])


def test_apply_autotile_brush_updates_neighbors_and_supports_undo() -> None:
    map_data = _make_map(4, 4)
    history = UndoRedoStack()

    apply_autotile_brush(
        map_data, 0, 1, 1, TERRAIN_BASE_TILE_IDS["estrada"], history=history, allow_legacy=True
    )
    apply_autotile_brush(
        map_data, 0, 2, 1, TERRAIN_BASE_TILE_IDS["estrada"], history=history, allow_legacy=True
    )

    grid = map_data["camadas"][0]["dados"]
    assert grid[1][1] == select_autotile_id("estrada", BIT_EAST)
    assert grid[1][2] == select_autotile_id("estrada", BIT_WEST)

    assert history.undo(map_data) is True
    assert grid[1][1] == select_autotile_id("estrada", 0)
    assert grid[1][2] == EMPTY_TILE
