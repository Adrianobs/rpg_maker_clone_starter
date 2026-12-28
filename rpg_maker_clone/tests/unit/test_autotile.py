"""Testes unitários para o cálculo puro de autotile em core/autotile.py."""

from __future__ import annotations

from core.autotile import (
    AUTOTILE_STRIDE,
    AUTOTILE_VARIANT_COUNT,
    BIT_EAST,
    BIT_NORTH,
    BIT_NORTHEAST,
    BIT_NORTHWEST,
    BIT_SOUTH,
    BIT_SOUTHEAST,
    BIT_SOUTHWEST,
    BIT_WEST,
    TERRAIN_BASE_TILE_IDS,
    VARIANT_TO_MASK,
    apply_autotile_batch,
    apply_autotile_brush,
    bitmask_to_variant,
    compute_autotile_for_cell,
    compute_neighbor_bitmask,
    compute_terrain_bitmask,
    erase_autotile_cells,
    get_autotile_cell_coords,
    get_autotile_mask,
    get_terrain_for_tile,
    make_autotile_id,
    select_autotile_id,
)
from core.drawing_tools import (
    EMPTY_TILE,
    UndoRedoStack,
    rasterize_circle,
    rasterize_polygon,
    rasterize_rectangle,
    rasterize_triangle,
)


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


def test_8_neighbor_bitmask_inner_corner_and_diagonal_conditioning() -> None:
    """Valida canto interno NE ausente e diagonal ignorada sem os dois ortogonais."""
    t0 = make_autotile_id(0, 0)
    full_mask = (
        BIT_NORTH
        | BIT_EAST
        | BIT_SOUTH
        | BIT_WEST
        | BIT_NORTHEAST
        | BIT_SOUTHEAST
        | BIT_SOUTHWEST
        | BIT_NORTHWEST
    )

    # 3x3 totalmente preenchido -> máscara completa
    grid_full = [[t0, t0, t0], [t0, t0, t0], [t0, t0, t0]]
    assert compute_terrain_bitmask(grid_full, 1, 1, 0) == full_mask

    # Remove apenas diagonal NE -> canto interno em NE distinto da variante cheia
    grid_inner = [[t0, t0, EMPTY_TILE], [t0, t0, t0], [t0, t0, t0]]
    inner_ne_mask = compute_terrain_bitmask(grid_inner, 1, 1, 0)
    assert inner_ne_mask == (full_mask & ~BIT_NORTHEAST)
    assert bitmask_to_variant(inner_ne_mask) != bitmask_to_variant(full_mask)
    assert make_autotile_id(0, inner_ne_mask) != make_autotile_id(0, full_mask)

    # Diagonal NE presente mas sem N e E -> bit NE permanece 0
    grid_diag_only = [
        [EMPTY_TILE, EMPTY_TILE, t0],
        [EMPTY_TILE, t0, EMPTY_TILE],
        [EMPTY_TILE, EMPTY_TILE, EMPTY_TILE],
    ]
    assert compute_terrain_bitmask(grid_diag_only, 1, 1, 0) == 0


def test_8_neighbor_isolation_and_vertical_sheet_coords() -> None:
    """Valida isolamento por terreno/tile comum e endereçamento 47 variantes + fallback legado."""
    t0 = make_autotile_id(0, 0)
    t1 = make_autotile_id(1, 0)
    grid = [
        [t1, t0, 5],
        [t0, t0, t0],
        [t0, t0, t1],
    ]
    # Apenas SW possui ambos ortogonais (S, W) e diagonal (SW) do terreno 0
    expected = BIT_NORTH | BIT_EAST | BIT_SOUTH | BIT_WEST | BIT_SOUTHWEST
    assert compute_terrain_bitmask(grid, 1, 1, 0) == expected

    assert len(VARIANT_TO_MASK) == AUTOTILE_VARIANT_COUNT == 47
    for k in (0, 2, 15):
        for variant, mask in VARIANT_TO_MASK.items():
            col, row = get_autotile_cell_coords(k, mask)
            assert col == variant % 4
            assert row == k * (AUTOTILE_STRIDE // 4) + (variant // 4)
            l_col, l_row = get_autotile_cell_coords(k, mask, legacy_16=True)
            assert l_col == (mask & 0x0F) % 4
            assert l_row == k * 4 + ((mask & 0x0F) // 4)


def test_erase_autotile_cells_recalculates_8_neighbors_and_undoes() -> None:
    """Apagar centro de bloco 3x3 recalcula todos os 8 vizinhos com undo único."""
    map_data = _make_map(5, 5)
    history = UndoRedoStack()
    t0 = make_autotile_id(0, 0)

    apply_autotile_batch(map_data, 0, rasterize_rectangle(1, 1, 3, 3, filled=True), t0)
    grid = map_data["camadas"][0]["dados"]
    snapshot_before_erase = [row[:] for row in grid]

    changes = erase_autotile_cells(map_data, 0, [(2, 2)], history=history)
    assert len(changes) == 9
    assert grid[2][2] == EMPTY_TILE
    # Vizinhos ortogonais perdem o lado voltado ao centro
    assert (get_autotile_mask(grid[1][2]) or 0) & BIT_SOUTH == 0
    assert (get_autotile_mask(grid[3][2]) or 0) & BIT_NORTH == 0
    assert (get_autotile_mask(grid[2][1]) or 0) & BIT_EAST == 0
    assert (get_autotile_mask(grid[2][3]) or 0) & BIT_WEST == 0
    # Vizinhos diagonais perdem o bit diagonal voltado ao centro
    assert (get_autotile_mask(grid[1][1]) or 0) & BIT_SOUTHEAST == 0
    assert (get_autotile_mask(grid[1][3]) or 0) & BIT_SOUTHWEST == 0
    assert (get_autotile_mask(grid[3][1]) or 0) & BIT_NORTHEAST == 0
    assert (get_autotile_mask(grid[3][3]) or 0) & BIT_NORTHWEST == 0

    assert history.undo(map_data) is True
    assert grid == snapshot_before_erase


def test_apply_autotile_batch_geometric_shapes_and_single_undo() -> None:
    """Valida rasterização em lote para rectangle, circle, triangle e polygon com undo único."""
    t0 = make_autotile_id(0, 0)
    full_mask = (
        BIT_NORTH
        | BIT_EAST
        | BIT_SOUTH
        | BIT_WEST
        | BIT_NORTHEAST
        | BIT_SOUTHEAST
        | BIT_SOUTHWEST
        | BIT_NORTHWEST
    )

    shapes = [
        ("rectangle", rasterize_rectangle(1, 1, 3, 3, filled=True), (2, 2)),
        ("circle", rasterize_circle(3, 3, 2, filled=True), (3, 3)),
        ("triangle", rasterize_triangle((3, 1), (1, 5), (5, 5), filled=True), (3, 4)),
        ("polygon", rasterize_polygon([(1, 1), (5, 1), (5, 5), (1, 5)], filled=True), (3, 3)),
    ]

    for _name, cells, interior in shapes:
        map_data = _make_map(7, 7)
        history = UndoRedoStack()
        grid = map_data["camadas"][0]["dados"]

        # Tile pré-existente adjacente para validar recálculo e reversão conjunta
        apply_autotile_brush(map_data, 0, 0, 1, t0)
        before = [row[:] for row in grid]

        changes = apply_autotile_batch(map_data, 0, cells, t0, history=history)
        assert changes
        ix, iy = interior
        assert get_autotile_mask(grid[iy][ix]) == full_mask

        assert history.undo(map_data) is True
        assert grid == before
