"""Testes unitários para folha de autotile vertical infinita e isolamento por terreno."""

from __future__ import annotations

from core.autotile import (
    AUTOTILE_BLOCK_ROWS,
    AUTOTILE_ID_BASE,
    BIT_EAST,
    BIT_NORTH,
    BIT_SOUTH,
    BIT_WEST,
    apply_autotile_brush,
    compute_autotile_for_cell,
    compute_terrain_bitmask,
    get_autotile_cell_coords,
    get_autotile_mask,
    get_terrain_index,
    is_autotile_id,
    make_autotile_id,
)
from core.map_data import DEFAULT_TILE_SIZE, create_map


def test_default_tile_size_is_32_and_legacy_valid() -> None:
    mapa = create_map("m32", "Mapa 32", largura=4, altura=4)
    assert mapa["tamanho_tile"] == 32
    assert DEFAULT_TILE_SIZE == 32

    for legacy_size in (16, 48, 64):
        legado = create_map(
            f"m{legacy_size}",
            f"Mapa {legacy_size}",
            largura=4,
            altura=4,
            tamanho_tile=legacy_size,
        )
        assert legado["tamanho_tile"] == legacy_size


def test_vertical_autotile_addressing_unbounded() -> None:
    for k in (0, 1, 2, 3, 12, 99):
        for mask in range(16):
            tid = make_autotile_id(k, mask)
            assert tid >= AUTOTILE_ID_BASE
            assert is_autotile_id(tid) is True
            assert get_terrain_index(tid) == k
            assert get_autotile_mask(tid) == mask
            col, row = get_autotile_cell_coords(k, mask)
            assert col == mask % 4
            assert row == k * AUTOTILE_BLOCK_ROWS + (mask // 4)
            l_col, l_row = get_autotile_cell_coords(k, mask, legacy_16=True)
            assert l_col == mask % 4
            assert l_row == k * 4 + (mask // 4)

    assert is_autotile_id(0) is False
    assert is_autotile_id(AUTOTILE_ID_BASE - 1) is False
    assert get_terrain_index(5) is None
    assert get_autotile_mask(5) is None


def test_bitmask_isolates_different_terrains_and_regular_tiles() -> None:
    grama = make_autotile_id(0, 0)
    agua = make_autotile_id(1, 0)
    comum = 5

    # Centro = grama; N = grama, E = agua, S = comum, W = grama
    grid = [
        [-1, grama, -1],
        [grama, grama, agua],
        [-1, comum, -1],
    ]
    mask = compute_terrain_bitmask(grid, 1, 1, terrain_index=0)
    assert mask == (BIT_NORTH | BIT_WEST)
    assert (mask & BIT_EAST) == 0
    assert (mask & BIT_SOUTH) == 0

    result = compute_autotile_for_cell(grid, 1, 1)
    assert result == (BIT_NORTH | BIT_WEST, make_autotile_id(0, BIT_NORTH | BIT_WEST))


def test_apply_autotile_brush_preserves_terrain_isolation() -> None:
    mapa = create_map("iso", "Isolamento", largura=4, altura=4)
    grama = make_autotile_id(0, 0)
    agua = make_autotile_id(1, 0)

    apply_autotile_brush(mapa, 0, 1, 1, grama)
    apply_autotile_brush(mapa, 0, 2, 1, agua)

    g_id = mapa["camadas"][0]["dados"][1][1]
    a_id = mapa["camadas"][0]["dados"][1][2]
    assert get_autotile_mask(g_id) == 0
    assert get_autotile_mask(a_id) == 0

    # Pinta grama ao sul da grama -> conecta apenas verticalmente entre gramas
    apply_autotile_brush(mapa, 0, 1, 2, grama)
    assert get_autotile_mask(mapa["camadas"][0]["dados"][1][1]) == BIT_SOUTH
    assert get_autotile_mask(mapa["camadas"][0]["dados"][2][1]) == BIT_NORTH
    assert get_autotile_mask(mapa["camadas"][0]["dados"][1][2]) == 0


def test_common_tiles_0_to_31_do_not_trigger_legacy_autotile_fallback() -> None:
    mapa = create_map("comum", "Tiles Comuns", largura=5, altura=5)
    grid = mapa["camadas"][0]["dados"]

    # Pinta tiles comuns na faixa 0..31 lado a lado via apply_autotile_brush
    apply_autotile_brush(mapa, 0, 1, 1, 0)
    apply_autotile_brush(mapa, 0, 2, 1, 0)
    apply_autotile_brush(mapa, 0, 1, 2, 16)
    apply_autotile_brush(mapa, 0, 2, 2, 31)

    assert grid[1][1] == 0
    assert grid[1][2] == 0
    assert grid[2][1] == 16
    assert grid[2][2] == 31
