"""Testes automatizados de interface do editor usando pytest-qt."""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt

from core.drawing_tools import EMPTY_TILE
from editor.main_window import EditorMainWindow


def _cell_center(tile_size: int, gx: int, gy: int) -> QPoint:
    return QPoint(gx * tile_size + tile_size // 2, gy * tile_size + tile_size // 2)


def test_main_splitter_resizes_panels_without_collapsing(qtbot) -> None:
    """WHEN o usuário redimensiona o QSplitter horizontal, THEN painéis atualizam sem colapsar."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)

    target_sizes = [280, 960, 360]
    window.main_splitter.setSizes(target_sizes)
    sizes = window.main_splitter.sizes()

    assert len(sizes) == 3
    assert all(size > 0 for size in sizes)
    assert sizes[0] >= 180
    assert sizes[1] >= 360


def test_layer_panel_controls_and_lock_blocks_canvas_edit(qtbot) -> None:
    """WHEN a camada está travada, THEN cliques no canvas não alteram nenhuma célula."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()

    assert len(window.layer_panel.layers) == 5

    window.layer_panel.visible_checkbox.setChecked(False)
    assert window.layer_panel.get_layer(0).visible is False

    window.layer_panel.opacity_slider.setValue(45)
    assert window.layer_panel.get_layer(0).opacity == 0.45

    window.layer_panel.locked_checkbox.setChecked(True)
    assert window.layer_panel.is_layer_locked(0) is True

    qtbot.mouseClick(
        window.canvas,
        Qt.MouseButton.LeftButton,
        pos=_cell_center(window.canvas.tile_size, 2, 2),
    )

    assert window.canvas.map_data["camadas"][0]["dados"][2][2] == EMPTY_TILE


def test_canvas_pencil_undo_and_redo(qtbot) -> None:
    """WHEN o usuário desenha com lápis e aciona desfazer/refazer, THEN estado é revertido."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()

    window.select_tool("pencil")
    window.canvas.set_active_tile_id(3)

    qtbot.mouseClick(
        window.canvas,
        Qt.MouseButton.LeftButton,
        pos=_cell_center(window.canvas.tile_size, 1, 1),
    )
    assert window.canvas.map_data["camadas"][0]["dados"][1][1] == 3

    window.undo_action.trigger()
    assert window.canvas.map_data["camadas"][0]["dados"][1][1] == EMPTY_TILE

    window.redo_action.trigger()
    assert window.canvas.map_data["camadas"][0]["dados"][1][1] == 3


def test_canvas_polygon_preview_and_close(qtbot) -> None:
    """WHEN o usuário clica 3 vértices com polígono livre, THEN pré-visualiza antes de fechar."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()

    window.select_tool("polygon")
    window.canvas.set_active_tile_id(5)
    ts = window.canvas.tile_size

    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 1, 1))
    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 4, 1))
    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 2, 4))

    assert len(window.canvas.preview_points) == 3
    assert window.canvas.map_data["camadas"][0]["dados"][1][1] == EMPTY_TILE

    assert window.canvas.finish_polygon() is True
    assert window.canvas.preview_points == []
    assert window.canvas.map_data["camadas"][0]["dados"][1][1] == 5


def test_canvas_triangle_three_clicks(qtbot) -> None:
    """WHEN o usuário clica 3 pontos com a ferramenta triângulo, THEN o triângulo é aplicado."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()

    window.select_tool("triangle")
    window.canvas.set_active_tile_id(2)
    ts = window.canvas.tile_size

    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 2, 2))
    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 6, 2))
    assert len(window.canvas.preview_points) == 2

    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 4, 5))
    assert window.canvas.preview_points == []
    assert window.canvas.map_data["camadas"][0]["dados"][2][2] == 2


def test_canvas_pencil_drag_continuous_single_undo_redo(qtbot) -> None:
    """WHEN o usuário arrasta o pincel em múltiplas células, THEN undo/redo atua em lote único."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()

    window.select_tool("pencil")
    window.canvas.set_active_tile_id(4)
    ts = window.canvas.tile_size
    grid = window.canvas.map_data["camadas"][0]["dados"]

    qtbot.mousePress(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 1, 1))
    qtbot.mouseMove(window.canvas, pos=_cell_center(ts, 2, 1))
    qtbot.mouseMove(window.canvas, pos=_cell_center(ts, 2, 1))  # célula repetida
    qtbot.mouseMove(window.canvas, pos=_cell_center(ts, 3, 1))
    qtbot.mouseRelease(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 3, 1))

    assert grid[1][1] == 4
    assert grid[1][2] == 4
    assert grid[1][3] == 4

    assert window.canvas.undo() is True
    assert grid[1][1] == EMPTY_TILE
    assert grid[1][2] == EMPTY_TILE
    assert grid[1][3] == EMPTY_TILE

    assert window.canvas.redo() is True
    assert grid[1][1] == 4
    assert grid[1][2] == 4
    assert grid[1][3] == 4


def test_canvas_pencil_drag_respects_locked_layer(qtbot) -> None:
    """WHEN a camada está travada, THEN arrastar o pincel não altera células nem o histórico."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()

    window.select_tool("pencil")
    window.canvas.set_active_tile_id(6)
    window.layer_panel.locked_checkbox.setChecked(True)
    ts = window.canvas.tile_size
    grid = window.canvas.map_data["camadas"][0]["dados"]

    qtbot.mousePress(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 1, 2))
    qtbot.mouseMove(window.canvas, pos=_cell_center(ts, 2, 2))
    qtbot.mouseMove(window.canvas, pos=_cell_center(ts, 3, 2))
    qtbot.mouseRelease(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 3, 2))

    assert grid[2][1] == EMPTY_TILE
    assert grid[2][2] == EMPTY_TILE
    assert grid[2][3] == EMPTY_TILE
    assert window.canvas.history.can_undo is False


def test_canvas_rectangle_drag_preview_and_confirm(qtbot) -> None:
    """WHEN o usuário arrasta com retângulo, THEN exibe pré-visualização antes de confirmar."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()

    window.select_tool("rectangle")
    window.canvas.set_active_tile_id(7)
    ts = window.canvas.tile_size
    grid = window.canvas.map_data["camadas"][0]["dados"]

    qtbot.mousePress(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 2, 2))
    qtbot.mouseMove(window.canvas, pos=_cell_center(ts, 4, 3))

    assert len(window.canvas.preview_points) == 4
    assert grid[2][2] == EMPTY_TILE

    qtbot.mouseRelease(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 4, 3))
    assert window.canvas.preview_points == []
    assert grid[2][2] == 7
    assert grid[3][4] == 7


def test_canvas_circle_drag_preview_and_confirm(qtbot) -> None:
    """WHEN o usuário arrasta com círculo, THEN exibe pré-visualização antes de confirmar."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()

    window.select_tool("circle")
    window.canvas.set_active_tile_id(8)
    ts = window.canvas.tile_size
    grid = window.canvas.map_data["camadas"][0]["dados"]

    qtbot.mousePress(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 5, 5))
    qtbot.mouseMove(window.canvas, pos=_cell_center(ts, 7, 5))

    assert window.canvas.preview_points == [(5, 5), (7, 5)]
    assert grid[5][5] == EMPTY_TILE

    qtbot.mouseRelease(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 7, 5))
    assert window.canvas.preview_points == []
    assert grid[5][5] == 8
    assert grid[5][7] == 8


def test_canvas_pencil_fast_drag_interpolates_cells_and_rectangle_clamps_border(qtbot) -> None:
    """Regressão: arraste rápido do pincel interpola células e retângulo fora da borda limita."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()

    canvas = window.canvas
    ts = canvas.tile_size
    grid = canvas.map_data["camadas"][0]["dados"]

    window.select_tool("pencil")
    canvas.set_active_tile_id(9)
    # Salto direto de (1, 1) para (5, 1) em único mouseMove
    qtbot.mousePress(canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 1, 1))
    qtbot.mouseMove(canvas, pos=_cell_center(ts, 5, 1))
    qtbot.mouseRelease(canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 5, 1))

    for x in range(1, 6):
        assert grid[1][x] == 9

    assert canvas.undo() is True
    for x in range(1, 6):
        assert grid[1][x] == EMPTY_TILE

    # Retângulo arrastado além da borda direita/inferior do mapa (16x12) limita a (15, 11)
    window.select_tool("rectangle")
    canvas.set_active_tile_id(5)
    qtbot.mousePress(canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 13, 10))
    outside_pos = QPoint(20 * ts, 15 * ts)
    qtbot.mouseMove(canvas, pos=outside_pos)
    assert len(canvas.preview_points) == 4
    qtbot.mouseRelease(canvas, Qt.MouseButton.LeftButton, pos=outside_pos)

    assert grid[10][13] == 5
    assert grid[11][15] == 5
