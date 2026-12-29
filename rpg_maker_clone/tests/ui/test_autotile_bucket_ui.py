"""Testes reais de UI (pytest-qt) para o balde com autotile em lote."""

from __future__ import annotations

import copy

from PySide6.QtCore import QPoint, Qt

from core.autotile import (
    AUTOTILE_ID_BASE,
    BIT_EAST,
    BIT_NORTH,
    BIT_NORTHEAST,
    BIT_NORTHWEST,
    BIT_SOUTH,
    BIT_SOUTHEAST,
    BIT_SOUTHWEST,
    BIT_WEST,
    get_autotile_mask,
    get_terrain_index,
)
from core.drawing_tools import EMPTY_TILE
from core.map_data import create_map
from editor.main_window import EditorMainWindow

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


def _cell_center(tile_size: int, col: int, row: int) -> QPoint:
    return QPoint(col * tile_size + tile_size // 2, row * tile_size + tile_size // 2)


def test_bucket_autotile_ui_fills_closed_area_and_undoes_in_single_step(qtbot) -> None:
    """WHEN o usuário seleciona um autotile na paleta unificada, ativa o Balde,
    clica em uma área vazia cercada no canvas e pressiona Ctrl+Z
    THEN toda a região é preenchida com bitmasks coerentes (centro 255 e bordas
    recortadas), sincronizando o minimapa, e um único Ctrl+Z reverte integralmente.
    """
    mapa = create_map("bucket_ui", "Mapa Balde Autotile", largura=5, altura=5)
    grid = mapa["camadas"][0]["dados"]
    wall_tile = 7
    for x in range(5):
        grid[0][x] = wall_tile
        grid[4][x] = wall_tile
    for y in range(5):
        grid[y][0] = wall_tile
        grid[y][4] = wall_tile

    snapshot_before = copy.deepcopy(grid)

    window = EditorMainWindow(map_data=mapa)
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)

    palette = window.tileset_palette
    ts = window.canvas.tile_size
    cols = palette.display_cols

    # 1) Seleciona o primeiro representante de autotile (terreno 0) na paleta unificada
    qtbot.mouseClick(
        palette.grid,
        Qt.MouseButton.LeftButton,
        pos=_cell_center(ts, 0 % cols, 0 // cols),
    )
    assert window.canvas.active_tile_id >= AUTOTILE_ID_BASE
    assert get_terrain_index(window.canvas.active_tile_id) == 0
    assert window.canvas.autotile_enabled is True

    # 2) Ativa a ferramenta Balde via atalho de teclado real (F)
    qtbot.keyClick(window, Qt.Key.Key_F)
    assert window.canvas.tool == "bucket"

    # 3) Clica no centro (2, 2) da área vazia cercada no canvas
    qtbot.mouseClick(
        window.canvas,
        Qt.MouseButton.LeftButton,
        pos=_cell_center(ts, 2, 2),
    )

    # Verifica preenchimento em lote: centro 255 e cantos coerentes
    assert get_terrain_index(grid[2][2]) == 0
    assert get_autotile_mask(grid[2][2]) == ALL_8_BITS
    assert get_autotile_mask(grid[1][1]) == (BIT_EAST | BIT_SOUTH | BIT_SOUTHEAST)
    assert get_autotile_mask(grid[1][3]) == (BIT_WEST | BIT_SOUTH | BIT_SOUTHWEST)
    assert get_autotile_mask(grid[3][1]) == (BIT_NORTH | BIT_EAST | BIT_NORTHEAST)
    assert get_autotile_mask(grid[3][3]) == (BIT_NORTH | BIT_WEST | BIT_NORTHWEST)
    assert grid[0][0] == wall_tile

    # Verifica sincronização entre canvas e minimapa
    assert window.minimap.map_data is window.canvas.map_data
    assert window.minimap.map_data["camadas"][0]["dados"][2][2] == grid[2][2]

    # 4) Pressiona Ctrl+Z e verifica reversão completa em passo único
    qtbot.keyClick(window, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    assert grid == snapshot_before
    assert grid[2][2] == EMPTY_TILE
    assert window.minimap.map_data["camadas"][0]["dados"][2][2] == EMPTY_TILE
