"""Testes reais de UI (pytest-qt) para borracha e formas geométricas com autotile 8-vizinhos."""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt

from core.autotile import (
    BIT_EAST,
    BIT_NORTH,
    BIT_NORTHEAST,
    BIT_NORTHWEST,
    BIT_SOUTH,
    BIT_SOUTHEAST,
    BIT_SOUTHWEST,
    BIT_WEST,
    get_autotile_mask,
    make_autotile_id,
)
from core.drawing_tools import EMPTY_TILE
from core.map_data import create_map
from editor.main_window import EditorMainWindow

FULL_8_MASK = (
    BIT_NORTH
    | BIT_EAST
    | BIT_SOUTH
    | BIT_WEST
    | BIT_NORTHEAST
    | BIT_SOUTHEAST
    | BIT_SOUTHWEST
    | BIT_NORTHWEST
)


def _cell_center(tile_size: int, gx: int, gy: int) -> QPoint:
    return QPoint(gx * tile_size + tile_size // 2, gy * tile_size + tile_size // 2)


def _assert_panels_synced(window: EditorMainWindow, mapa: dict) -> None:
    assert window.minimap.map_data is window.canvas.map_data
    assert window.minimap.tileset_cache is window.canvas.tileset_cache
    assert window.layer_panel.layer_list.count() == len(mapa["camadas"])
    assert window.layer_panel.current_layer_index() == window.canvas.active_layer
    assert window.event_inspector.pos_x_spin.maximum() == mapa["largura"] - 1
    assert window.event_inspector.pos_y_spin.maximum() == mapa["altura"] - 1


def test_eraser_click_drag_and_shift_rect_recalculate_autotile_neighbors_with_single_undo(
    qtbot,
) -> None:
    """Valida borracha (clique, arraste e Shift+retângulo) recalculando 8 vizinhos com undo único."""
    mapa = create_map("auto_erase_ui", "Autotile Borracha UI", largura=8, altura=8)
    window = EditorMainWindow(map_data=mapa)
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)

    ts = window.canvas.tile_size
    layer0 = window.canvas.map_data["camadas"][0]["dados"]

    # Seleciona representante de terreno 0 na paleta unificada e desenha retângulo 3x3 em (1,1)..(3,3)
    qtbot.mouseClick(
        window.tileset_palette.grid,
        Qt.MouseButton.LeftButton,
        pos=_cell_center(ts, 0, 0),
    )
    assert window.canvas.autotile_enabled is True
    assert window.canvas.active_tile_id == make_autotile_id(0, 0)

    window.tool_actions["rectangle"].trigger()
    qtbot.mousePress(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 1, 1))
    qtbot.mouseMove(window.canvas, pos=_cell_center(ts, 3, 3))
    qtbot.mouseRelease(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 3, 3))

    assert get_autotile_mask(layer0[2][2]) == FULL_8_MASK
    snapshot_3x3 = [row[:] for row in layer0]

    # 1) Borracha — clique simples no centro (2,2) recalcula os 8 vizinhos
    window.tool_actions["eraser"].trigger()
    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 2, 2))
    assert layer0[2][2] == EMPTY_TILE
    assert (get_autotile_mask(layer0[1][2]) or 0) & BIT_SOUTH == 0
    assert (get_autotile_mask(layer0[1][1]) or 0) & BIT_SOUTHEAST == 0

    window.canvas.setFocus()
    qtbot.keyClick(window.canvas, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    assert layer0 == snapshot_3x3

    # 2) Borracha — arraste contínuo em (2,1) -> (2,2) com undo único
    qtbot.mousePress(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 2, 1))
    qtbot.mouseMove(window.canvas, pos=_cell_center(ts, 2, 2))
    qtbot.mouseRelease(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 2, 2))
    assert layer0[1][2] == EMPTY_TILE
    assert layer0[2][2] == EMPTY_TILE
    assert (get_autotile_mask(layer0[1][1]) or 0) & BIT_EAST == 0

    qtbot.keyClick(window.canvas, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    assert layer0 == snapshot_3x3

    # 3) Borracha — Shift + arraste retangular em (2,1)..(3,2) com undo único
    qtbot.mousePress(
        window.canvas,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.ShiftModifier,
        pos=_cell_center(ts, 2, 1),
    )
    qtbot.mouseMove(window.canvas, pos=_cell_center(ts, 3, 2))
    qtbot.mouseRelease(
        window.canvas,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.ShiftModifier,
        pos=_cell_center(ts, 3, 2),
    )
    assert layer0[1][2] == EMPTY_TILE
    assert layer0[2][3] == EMPTY_TILE
    assert (get_autotile_mask(layer0[3][2]) or 0) & BIT_NORTH == 0

    qtbot.keyClick(window.canvas, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    assert layer0 == snapshot_3x3

    _assert_panels_synced(window, mapa)


def test_geometric_tools_autotile_batch_and_single_undo(qtbot) -> None:
    """Valida rectangle, circle, triangle e polygon em lote com autotile, undo único e sync."""
    mapa = create_map("auto_shapes_ui", "Autotile Formas UI", largura=9, altura=9)
    window = EditorMainWindow(map_data=mapa)
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)

    ts = window.canvas.tile_size
    layer0 = window.canvas.map_data["camadas"][0]["dados"]
    empty_snapshot = [row[:] for row in layer0]

    qtbot.mouseClick(
        window.tileset_palette.grid,
        Qt.MouseButton.LeftButton,
        pos=_cell_center(ts, 0, 0),
    )
    assert window.canvas.autotile_enabled is True
    window.canvas.setFocus()

    # 1) Retângulo 3x3 em (1,1)..(3,3)
    window.tool_actions["rectangle"].trigger()
    qtbot.mousePress(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 1, 1))
    qtbot.mouseMove(window.canvas, pos=_cell_center(ts, 3, 3))
    qtbot.mouseRelease(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 3, 3))
    assert get_autotile_mask(layer0[2][2]) == FULL_8_MASK
    qtbot.keyClick(window.canvas, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    assert layer0 == empty_snapshot

    # 2) Círculo de raio 2 centrado em (4,4)
    window.tool_actions["circle"].trigger()
    qtbot.mousePress(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 4, 4))
    qtbot.mouseMove(window.canvas, pos=_cell_center(ts, 6, 4))
    qtbot.mouseRelease(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 6, 4))
    assert get_autotile_mask(layer0[4][4]) == FULL_8_MASK
    qtbot.keyClick(window.canvas, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    assert layer0 == empty_snapshot

    # 3) Triângulo com 3 cliques reais
    window.tool_actions["triangle"].trigger()
    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 4, 1))
    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 1, 6))
    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 7, 6))
    assert get_autotile_mask(layer0[5][4]) == FULL_8_MASK
    qtbot.keyClick(window.canvas, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    assert layer0 == empty_snapshot

    # 4) Polígono com 4 cliques reais + duplo clique para fechar
    window.tool_actions["polygon"].trigger()
    for gx, gy in ((2, 2), (6, 2), (6, 6), (2, 6)):
        qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, gx, gy))
    qtbot.mouseDClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 2, 6))
    assert get_autotile_mask(layer0[4][4]) == FULL_8_MASK
    qtbot.keyClick(window.canvas, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    assert layer0 == empty_snapshot

    _assert_panels_synced(window, mapa)
