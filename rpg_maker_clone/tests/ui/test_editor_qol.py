"""Testes de UI (pytest-qt) para recursos de qualidade de vida do editor."""

from __future__ import annotations

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QWheelEvent

from core.autotile import BIT_EAST, BIT_WEST, TERRAIN_BASE_TILE_IDS, select_autotile_id
from core.drawing_tools import EMPTY_TILE
from editor.main_window import EditorMainWindow
from editor.map_canvas import create_empty_map


def test_eyedropper_active_layer_and_fallback(qtbot) -> None:
    map_data = create_empty_map(width=6, height=6, layer_count=3)
    map_data["camadas"][0]["dados"][1][1] = 3
    map_data["camadas"][1]["dados"][2][2] = 7

    window = EditorMainWindow(map_data=map_data)
    qtbot.addWidget(window)
    window.show()

    # Camada ativa 0 possui tile 3 em (1, 1)
    window.canvas.set_active_layer(0)
    picked_active = window.canvas.pick_tile_at(1, 1)
    assert picked_active == 3
    assert window.canvas.active_tile_id == 3
    assert window.tileset_palette.selected_tile_id == 3

    # Camada ativa 0 está vazia em (2, 2), mas camada 1 visível possui tile 7
    picked_fallback = window.canvas.pick_tile_at(2, 2)
    assert picked_fallback == 7
    assert window.canvas.active_tile_id == 7
    assert window.tileset_palette.selected_tile_id == 7


def test_keyboard_shortcuts_and_grid_toggle(qtbot) -> None:
    window = EditorMainWindow(map_data=create_empty_map(width=6, height=6))
    qtbot.addWidget(window)
    window.show()

    assert window.canvas.show_grid is True
    assert window.canvas.toggle_grid() is False
    assert window.grid_action.isChecked() is False

    window.select_tool("eraser")
    assert window.canvas.tool == "eraser"
    window.select_tool("bucket")
    assert window.canvas.tool == "bucket"
    window.select_tool("pencil")
    assert window.canvas.tool == "pencil"

    # Garante que todos os atalhos exigidos estão registrados
    registered_keys = {shortcut.key().toString() for shortcut in window.shortcuts}
    assert {"G", "B", "E", "F", "Ctrl+Z", "Ctrl+Y"}.issubset(registered_keys)


def test_zoom_limits_pan_and_minimap_sync(qtbot) -> None:
    window = EditorMainWindow(map_data=create_empty_map(width=10, height=10))
    qtbot.addWidget(window)
    window.show()

    # Zoom acima do máximo é limitado a MAX_ZOOM
    window.canvas.set_zoom(100.0)
    assert window.canvas.zoom == window.canvas.MAX_ZOOM

    # Zoom abaixo do mínimo é limitado a MIN_ZOOM
    window.canvas.set_zoom(0.01)
    assert window.canvas.zoom == window.canvas.MIN_ZOOM

    # Ctrl + roda do mouse altera zoom
    wheel_up = QWheelEvent(
        QPointF(10, 10),
        QPointF(10, 10),
        window.canvas.pos(),
        window.canvas.pos(),
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.ControlModifier,
        Qt.ScrollPhase.NoScrollPhase,
        False,
    )
    window.canvas.wheelEvent(wheel_up)

    # Pan atualiza o retângulo do minimapa sem pintar tiles
    window.canvas.set_zoom(2.0)
    window.canvas.set_pan_offset(QPointF(-64.0, -32.0))
    assert window.minimap.viewport_rect.x() > 0.0
    assert window.minimap.viewport_rect.y() > 0.0
    assert window.canvas.map_data["camadas"][0]["dados"][0][0] == EMPTY_TILE


def test_canvas_copy_paste_region_single_undo(qtbot) -> None:
    map_data = create_empty_map(width=6, height=6, layer_count=2)
    map_data["camadas"][0]["dados"][0][0] = 2
    map_data["camadas"][1]["dados"][0][1] = 4

    window = EditorMainWindow(map_data=map_data)
    qtbot.addWidget(window)

    window.canvas.copy_region_to_clipboard(0, 0, 1, 0)
    changes = window.canvas.paste_clipboard_at(3, 3)
    assert len(changes) == 2
    assert map_data["camadas"][0]["dados"][3][3] == 2
    assert map_data["camadas"][1]["dados"][3][4] == 4

    assert window.canvas.undo() is True
    assert map_data["camadas"][0]["dados"][3][3] == EMPTY_TILE
    assert map_data["camadas"][1]["dados"][3][4] == EMPTY_TILE


def test_canvas_autotile_mode(qtbot) -> None:
    map_data = create_empty_map(width=5, height=5, layer_count=1)
    window = EditorMainWindow(map_data=map_data)
    qtbot.addWidget(window)

    window.autotile_action.setChecked(True)
    assert window.canvas.autotile_enabled is True
    window.canvas.set_active_tile_id(TERRAIN_BASE_TILE_IDS["grama"])

    ts = window.canvas.tile_size
    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=QPointF(ts * 1 + 4, ts * 1 + 4).toPoint())
    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=QPointF(ts * 2 + 4, ts * 1 + 4).toPoint())

    grid = map_data["camadas"][0]["dados"]
    assert grid[1][1] == select_autotile_id("grama", BIT_EAST)
    assert grid[1][2] == select_autotile_id("grama", BIT_WEST)
