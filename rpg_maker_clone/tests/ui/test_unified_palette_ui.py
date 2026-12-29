"""Testes de UI (pytest-qt) para a paleta unificada de autotiles e tiles fixos."""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt

from core.autotile import AUTOTILE_ID_BASE, get_terrain_index, make_autotile_id
from core.map_data import create_map
from editor.main_window import EditorMainWindow


def _cell_center(tile_size: int, col: int, row: int) -> QPoint:
    return QPoint(col * tile_size + tile_size // 2, row * tile_size + tile_size // 2)


def test_unified_palette_shows_one_representative_per_terrain_followed_by_fixed_tiles(
    qtbot,
) -> None:
    """WHEN EditorMainWindow abre com autotile_padrao.png e tileset_padrao.png
    THEN exibe 1 ícone por terreno de autotile no topo, seguido pelos tiles fixos,
    sem barra horizontal (ScrollBarAlwaysOff), e cliques emitem os IDs corretos.
    """
    mapa = create_map("unified_ui", "Mapa Paleta Unificada", largura=8, altura=6)
    window = EditorMainWindow(map_data=mapa)
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)

    palette = window.tileset_palette
    assert palette.isVisible() is True
    assert palette.is_fallback is False
    assert palette.is_autotile_fallback is False
    assert palette.horizontalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAlwaysOff

    # 1 representante por terreno de autotile (>= 10), sem listar as 16/47 variantes
    terrain_count = palette.autotile_count
    fixed_count = palette.fixed_tile_count
    assert terrain_count >= 10
    assert fixed_count == 104
    items = palette.grid.item_tile_ids
    assert len(items) == terrain_count + fixed_count
    assert items[:terrain_count] == [make_autotile_id(k, 0) for k in range(terrain_count)]
    assert items[terrain_count:] == list(range(fixed_count))

    ts = window.canvas.tile_size
    cols = palette.display_cols

    # Clique em representante de autotile (terreno 3) emite tile_id >= AUTOTILE_ID_BASE
    emitted: list[int] = []
    palette.tile_selected.connect(emitted.append)

    terrain_idx = 3
    qtbot.mouseClick(
        palette.grid,
        Qt.MouseButton.LeftButton,
        pos=_cell_center(ts, terrain_idx % cols, terrain_idx // cols),
    )
    assert emitted[-1] >= AUTOTILE_ID_BASE
    assert get_terrain_index(emitted[-1]) == terrain_idx
    assert window.canvas.active_tile_id == emitted[-1]
    assert window.canvas.autotile_enabled is True

    # Clique em tile fixo (id = 5) logo abaixo dos autotiles emite ID comum (0 <= id < BASE)
    fixed_id = 5
    fixed_slot = terrain_count + fixed_id
    qtbot.mouseClick(
        palette.grid,
        Qt.MouseButton.LeftButton,
        pos=_cell_center(ts, fixed_slot % cols, fixed_slot // cols),
    )
    assert 0 <= emitted[-1] < AUTOTILE_ID_BASE
    assert emitted[-1] == fixed_id
    assert window.canvas.active_tile_id == fixed_id
    assert window.canvas.autotile_enabled is False

    # Redimensionar o splitter mantém ScrollBarAlwaysOff e preserva seleção correta
    window.main_splitter.setSizes([220, 1380])
    qtbot.wait(30)
    assert palette.horizontalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAlwaysOff
    narrow_cols = palette.display_cols
    assert narrow_cols < 8
    assert palette.grid.width() <= palette.viewport().width()

    # Clique no representante de terreno 7 na grade estreita
    t7_col, t7_row = 7 % narrow_cols, 7 // narrow_cols
    qtbot.mouseClick(
        palette.grid,
        Qt.MouseButton.LeftButton,
        pos=_cell_center(ts, t7_col, t7_row),
    )
    assert palette.selected_tile_id == make_autotile_id(7, 0)
    assert window.canvas.active_tile_id == make_autotile_id(7, 0)

    # Sincronização dos painéis
    assert window.minimap.map_data is window.canvas.map_data
    assert window.layer_panel.layer_list.count() == 5
    assert window.event_inspector.pos_x_spin.maximum() == mapa["largura"] - 1
    assert window.event_inspector.pos_y_spin.maximum() == mapa["altura"] - 1
