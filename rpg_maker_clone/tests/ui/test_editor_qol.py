"""Testes de UI (pytest-qt) para recursos de qualidade de vida do editor."""

from __future__ import annotations

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent

from core.autotile import BIT_EAST, BIT_WEST, TERRAIN_BASE_TILE_IDS, select_autotile_id
from core.drawing_tools import EMPTY_TILE
from editor.main_window import EditorMainWindow
from editor.map_canvas import create_empty_map


def _cell_center(tile_size: int, gx: int, gy: int) -> QPoint:
    return QPoint(gx * tile_size + tile_size // 2, gy * tile_size + tile_size // 2)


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


def test_real_mouse_eyedropper_right_click_alt_click_and_hidden_layer(qtbot) -> None:
    """Regressão: conta-gotas via clique direito e Alt+clique ignora camadas ocultas."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()
    ts = window.canvas.tile_size

    window.canvas.map_data["camadas"][0]["dados"][1][1] = 5
    window.canvas.map_data["camadas"][2]["dados"][2][2] = 9
    window.canvas.map_data["camadas"][4]["dados"][2][2] = 14

    # Clique direito copia tile 5 da camada ativa 0
    qtbot.mouseClick(window.canvas, Qt.MouseButton.RightButton, pos=_cell_center(ts, 1, 1))
    assert window.canvas.active_tile_id == 5
    assert window.tileset_palette.selected_tile_id == 5

    # Oculta camada 4 no LayerPanel -> Alt+clique em (2, 2) deve pegar tile 9 da camada 2 visível
    window.layer_panel.layer_list.setCurrentRow(4)
    window.layer_panel.visible_checkbox.setChecked(False)
    window.layer_panel.layer_list.setCurrentRow(0)

    qtbot.mouseClick(
        window.canvas,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.AltModifier,
        pos=_cell_center(ts, 2, 2),
    )
    assert window.canvas.active_tile_id == 9
    assert window.tileset_palette.selected_tile_id == 9


def test_real_keyboard_shortcuts_via_keyclick_and_safe_in_line_edit(qtbot) -> None:
    """Regressão: G, B, E, F, Ctrl+Z e Ctrl+Y funcionam com keyClick sem interferir em QLineEdit."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()
    canvas = window.canvas
    ts = canvas.tile_size

    canvas.setFocus()
    qtbot.keyClick(canvas, Qt.Key.Key_G)
    assert canvas.show_grid is False
    assert window.grid_action.isChecked() is False

    qtbot.keyClick(canvas, Qt.Key.Key_E)
    assert canvas.tool == "eraser"
    qtbot.keyClick(canvas, Qt.Key.Key_F)
    assert canvas.tool == "bucket"
    qtbot.keyClick(canvas, Qt.Key.Key_B)
    assert canvas.tool == "pencil"

    canvas.set_active_tile_id(6)
    qtbot.mouseClick(canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 2, 2))
    assert canvas.map_data["camadas"][0]["dados"][2][2] == 6

    qtbot.keyClick(canvas, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    assert canvas.map_data["camadas"][0]["dados"][2][2] == EMPTY_TILE

    qtbot.keyClick(canvas, Qt.Key.Key_Y, Qt.KeyboardModifier.ControlModifier)
    assert canvas.map_data["camadas"][0]["dados"][2][2] == 6

    # Digitar B/E/F/G em um campo de texto do inspetor não deve trocar ferramenta nem grade
    window.event_mode_action.setChecked(True)
    qtbot.mouseDClick(canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 1, 1))
    window.event_inspector.cmd_value_input.setFocus()
    qtbot.keyClicks(window.event_inspector.cmd_value_input, "Bem-vindo fogo")
    assert window.event_inspector.cmd_value_input.text() == "Bem-vindo fogo"
    assert canvas.event_mode is True
    assert canvas.show_grid is False


def test_real_select_tool_ctrl_c_ctrl_v_multilayer_and_space_pan(qtbot) -> None:
    """Regressão: ferramenta Seleção + Ctrl+C / Ctrl+V via mouse/teclado e Espaço+pan."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()
    canvas = window.canvas
    ts = canvas.tile_size

    canvas.map_data["camadas"][0]["dados"][0][0] = 3
    canvas.map_data["camadas"][1]["dados"][1][1] = 7
    canvas.map_data["camadas"][2]["dados"][0][1] = 11

    # Trava camada 2 para garantir que a colagem respeite camadas travadas
    window.layer_panel.layer_list.setCurrentRow(2)
    window.layer_panel.locked_checkbox.setChecked(True)
    window.layer_panel.layer_list.setCurrentRow(0)

    # Seleciona região (0,0)..(1,1) com a ferramenta Seleção na toolbar
    window.tool_actions["select"].trigger()
    assert canvas.tool == "select"

    qtbot.mousePress(canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 0, 0))
    qtbot.mouseMove(canvas, pos=_cell_center(ts, 1, 1))
    qtbot.mouseRelease(canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 1, 1))
    assert canvas.selection_rect == (0, 0, 1, 1)

    qtbot.keyClick(canvas, Qt.Key.Key_C, Qt.KeyboardModifier.ControlModifier)
    qtbot.mouseClick(canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 4, 3))
    qtbot.keyClick(canvas, Qt.Key.Key_V, Qt.KeyboardModifier.ControlModifier)

    assert canvas.map_data["camadas"][0]["dados"][3][4] == 3
    assert canvas.map_data["camadas"][1]["dados"][4][5] == 7
    assert canvas.map_data["camadas"][2]["dados"][3][5] == EMPTY_TILE  # camada 2 travada

    qtbot.keyClick(canvas, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    assert canvas.map_data["camadas"][0]["dados"][3][4] == EMPTY_TILE
    assert canvas.map_data["camadas"][1]["dados"][4][5] == EMPTY_TILE

    # Espaço + arraste faz pan mesmo quando o foco estava na lista de camadas
    window.select_tool("pencil")
    window.layer_panel.layer_list.setFocus()
    qtbot.keyPress(window.layer_panel.layer_list, Qt.Key.Key_Space)
    qtbot.mousePress(canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 2, 2))
    qtbot.mouseMove(canvas, pos=_cell_center(ts, 3, 3))
    qtbot.mouseRelease(canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 3, 3))
    qtbot.keyRelease(canvas, Qt.Key.Key_Space)

    assert canvas.pan_offset.x() != 0.0
    assert canvas.map_data["camadas"][0]["dados"][2][2] == EMPTY_TILE


def test_autotile_continuous_drag_updates_neighbors_and_single_undo(qtbot) -> None:
    """Regressão: arrastar o pincel com Autotile ativo atualiza vizinhos em todo o traço."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()
    canvas = window.canvas
    ts = canvas.tile_size

    window.autotile_action.setChecked(True)
    canvas.set_active_tile_id(TERRAIN_BASE_TILE_IDS["grama"])

    qtbot.mousePress(canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 1, 2))
    qtbot.mouseMove(canvas, pos=_cell_center(ts, 2, 2))
    qtbot.mouseMove(canvas, pos=_cell_center(ts, 3, 2))
    qtbot.mouseRelease(canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 3, 2))

    grid = canvas.map_data["camadas"][0]["dados"]
    assert grid[2][1] == select_autotile_id("grama", BIT_EAST)
    assert grid[2][2] == select_autotile_id("grama", BIT_WEST | BIT_EAST)
    assert grid[2][3] == select_autotile_id("grama", BIT_WEST)

    qtbot.keyClick(canvas, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    assert (grid[2][1], grid[2][2], grid[2][3]) == (EMPTY_TILE, EMPTY_TILE, EMPTY_TILE)
