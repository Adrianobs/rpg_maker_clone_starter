"""Testes unitários para preenchimento em lote de autotile com o balde (flood fill)."""

from __future__ import annotations

import copy

from core.autotile import (
    BIT_EAST,
    BIT_NORTH,
    BIT_NORTHEAST,
    BIT_NORTHWEST,
    BIT_SOUTH,
    BIT_SOUTHEAST,
    BIT_SOUTHWEST,
    BIT_WEST,
    apply_autotile_brush,
    get_autotile_mask,
    get_terrain_index,
    make_autotile_id,
)
from core.drawing_tools import EMPTY_TILE, UndoRedoStack, apply_bucket
from core.map_data import create_map

ALL_8_BITS = (
    BIT_NORTH
    | BIT_EAST
    | BIT_SOUTH
    | BIT_WEST
    | BIT_NORTHEAST
    | BIT_SOUTHEAST
    | BIT_SOUTHWEST
    | BIT_NORTHWEST
)


def test_bucket_autotile_closed_area_calculates_center_and_borders_in_batch() -> None:
    """WHEN apply_bucket é executado com autotile dentro de área vazia fechada 3x3
    THEN toda a região é preenchida em lote, centro recebe 255 e bordas/cantos
    recebem máscaras externas coerentes.
    """
    map_data = create_map("b1", "Balde Fechado", 5, 5)
    grid = map_data["camadas"][0]["dados"]
    wall_tile = 7

    # Cercar área interna (1..3, 1..3) com tile comum
    for x in range(5):
        grid[0][x] = wall_tile
        grid[4][x] = wall_tile
    for y in range(5):
        grid[y][0] = wall_tile
        grid[y][4] = wall_tile

    history = UndoRedoStack()
    terrain_0 = make_autotile_id(0, 0)
    changes = apply_bucket(map_data, 0, 2, 2, terrain_0, history=history)

    assert len(changes) == 9
    # Parede comum intacta
    assert grid[0][0] == wall_tile
    assert grid[4][4] == wall_tile

    # Centro (2, 2) tem todas as 8 conexões ativas
    assert get_terrain_index(grid[2][2]) == 0
    assert get_autotile_mask(grid[2][2]) == ALL_8_BITS

    # Cantos externos da área 3x3
    assert get_autotile_mask(grid[1][1]) == (BIT_EAST | BIT_SOUTH | BIT_SOUTHEAST)
    assert get_autotile_mask(grid[1][3]) == (BIT_WEST | BIT_SOUTH | BIT_SOUTHWEST)
    assert get_autotile_mask(grid[3][1]) == (BIT_NORTH | BIT_EAST | BIT_NORTHEAST)
    assert get_autotile_mask(grid[3][3]) == (BIT_NORTH | BIT_WEST | BIT_NORTHWEST)

    # Bordas retas
    assert get_autotile_mask(grid[1][2]) == (
        BIT_EAST | BIT_SOUTH | BIT_WEST | BIT_SOUTHEAST | BIT_SOUTHWEST
    )
    assert get_autotile_mask(grid[3][2]) == (
        BIT_NORTH | BIT_EAST | BIT_WEST | BIT_NORTHEAST | BIT_NORTHWEST
    )


def test_bucket_autotile_connects_same_terrain_and_isolates_other_terrains() -> None:
    """WHEN apply_bucket preenche região adjacente ao mesmo terreno e a outro terreno
    THEN vizinhos do mesmo terreno são recalculados e outros terrenos/tiles comuns ficam intactos.
    """
    map_data = create_map("b2", "Balde Vizinhos", 6, 4)
    grid = map_data["camadas"][0]["dados"]
    terrain_0 = make_autotile_id(0, 0)
    terrain_1 = make_autotile_id(1, 0)
    common_tile = 5

    # Coluna x=1: terreno 0 (mesmo terreno que será preenchido)
    for y in range(4):
        apply_autotile_brush(map_data, 0, 1, y, terrain_0)
    # Coluna x=4: terreno 1 (terreno diferente)
    for y in range(4):
        apply_autotile_brush(map_data, 0, 4, y, terrain_1)
    # Parede de tile comum em x=0 e x=5
    for y in range(4):
        grid[y][0] = common_tile
        grid[y][5] = common_tile

    before_terrain_1_col = [grid[y][4] for y in range(4)]
    before_common_col = [grid[y][0] for y in range(4)]

    # Preenche região vazia entre x=2..3, y=0..3 com terreno 0
    history = UndoRedoStack()
    changes = apply_bucket(map_data, 0, 2, 1, terrain_0, history=history)
    assert changes

    # Vizinho existente em (1, 1) agora conecta ao Leste, NE e SE
    mask_neighbor = get_autotile_mask(grid[1][1])
    assert mask_neighbor is not None
    assert mask_neighbor & BIT_EAST
    assert mask_neighbor & BIT_NORTHEAST
    assert mask_neighbor & BIT_SOUTHEAST

    # Célula preenchida em (2, 1) conecta em todas as 8 direções
    assert get_autotile_mask(grid[1][2]) == ALL_8_BITS

    # Outro terreno (x=4) e tile comum (x=0) permanecem idênticos
    assert [grid[y][4] for y in range(4)] == before_terrain_1_col
    assert [grid[y][0] for y in range(4)] == before_common_col


def test_bucket_autotile_undo_reverts_region_and_neighbors_in_single_step() -> None:
    """WHEN balde com autotile é aplicado e desfeito no UndoRedoStack
    THEN região preenchida e vizinhos recalculados voltam ao estado exato em 1 passo.
    """
    map_data = create_map("b3", "Balde Undo", 5, 4)
    terrain_0 = make_autotile_id(0, 0)

    # Coloca uma coluna prévia do mesmo terreno em x=0
    for y in range(4):
        apply_autotile_brush(map_data, 0, 0, y, terrain_0)

    snapshot_before = copy.deepcopy(map_data["camadas"][0]["dados"])

    history = UndoRedoStack()
    changes = apply_bucket(map_data, 0, 2, 2, terrain_0, history=history)
    assert changes
    assert map_data["camadas"][0]["dados"] != snapshot_before

    # Único undo restaura tudo (região preenchida + vizinhos em x=0)
    assert history.undo(map_data) is True
    assert map_data["camadas"][0]["dados"] == snapshot_before
    assert history.can_undo is False

    # Redo reaplica tudo
    assert history.redo(map_data) is True
    assert map_data["camadas"][0]["dados"][2][2] != EMPTY_TILE


def test_bucket_autotile_noop_when_clicking_same_terrain() -> None:
    """Clicar com balde de autotile sobre o mesmo terreno não gera alterações."""
    map_data = create_map("b4", "Balde Noop", 3, 3)
    terrain_0 = make_autotile_id(0, 0)
    history = UndoRedoStack()
    apply_bucket(map_data, 0, 1, 1, terrain_0, history=history)

    second_changes = apply_bucket(map_data, 0, 1, 1, terrain_0, history=history)
    assert second_changes == []
