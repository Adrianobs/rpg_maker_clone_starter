"""Testes de UI para borracha por arraste contínuo e retangular com Shift."""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt

from core.drawing_tools import EMPTY_TILE
from editor.main_window import EditorMainWindow


def _cell_center(tile_size: int, gx: int, gy: int) -> QPoint:
    return QPoint(gx * tile_size + tile_size // 2, gy * tile_size + tile_size // 2)


def test_eraser_continuous_drag_single_undo_redo(qtbot) -> None:
    """WHEN o usuário arrasta a borracha sobre múltiplas células, THEN um undo/redo reverte/restaura tudo."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()

    canvas = window.canvas
    ts = canvas.tile_size
    grid = canvas.map_data["camadas"][0]["dados"]
    for x, y in ((1, 1), (2, 1), (3, 1)):
        grid[y][x] = 4

    window.select_tool("eraser")
    qtbot.mousePress(canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 1, 1))
    qtbot.mouseMove(canvas, pos=_cell_center(ts, 2, 1))
    qtbot.mouseMove(canvas, pos=_cell_center(ts, 2, 1))  # célula repetida
    qtbot.mouseMove(canvas, pos=_cell_center(ts, 3, 1))
    qtbot.mouseRelease(canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 3, 1))

    assert grid[1][1] == EMPTY_TILE
    assert grid[1][2] == EMPTY_TILE
    assert grid[1][3] == EMPTY_TILE

    assert canvas.undo() is True
    assert (grid[1][1], grid[1][2], grid[1][3]) == (4, 4, 4)
    assert canvas.history.can_undo is False

    assert canvas.redo() is True
    assert (grid[1][1], grid[1][2], grid[1][3]) == (EMPTY_TILE, EMPTY_TILE, EMPTY_TILE)


def test_eraser_drag_blocked_on_locked_layer(qtbot) -> None:
    """WHEN a camada está travada, THEN borracha por arraste (com ou sem Shift) não altera nada."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()

    canvas = window.canvas
    ts = canvas.tile_size
    grid = canvas.map_data["camadas"][0]["dados"]
    grid[1][1] = 2
    grid[1][2] = 2
    grid[2][2] = 2

    window.layer_panel.locked_checkbox.setChecked(True)
    window.select_tool("eraser")

    # Arraste contínuo sem Shift
    qtbot.mousePress(canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 1, 1))
    qtbot.mouseMove(canvas, pos=_cell_center(ts, 2, 1))
    qtbot.mouseRelease(canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 2, 1))

    assert grid[1][1] == 2
    assert grid[1][2] == 2
    assert canvas.history.can_undo is False

    # Arraste retangular com Shift
    qtbot.mousePress(
        canvas,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.ShiftModifier,
        pos=_cell_center(ts, 1, 1),
    )
    qtbot.mouseMove(
        canvas,
        pos=_cell_center(ts, 2, 2),
    )
    assert canvas.preview_points == []
    qtbot.mouseRelease(canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 2, 2))

    assert grid[1][1] == 2
    assert grid[2][2] == 2
    assert canvas.history.can_undo is False


def test_eraser_shift_drag_rectangle_preview_and_undo_redo(qtbot) -> None:
    """WHEN o usuário segura Shift e arrasta com a borracha, THEN mostra preview e apaga retângulo ao soltar."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()

    canvas = window.canvas
    ts = canvas.tile_size
    grid = canvas.map_data["camadas"][0]["dados"]
    for y in range(1, 4):
        for x in range(1, 4):
            grid[y][x] = 6

    window.select_tool("eraser")
    qtbot.mousePress(
        canvas,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.ShiftModifier,
        pos=_cell_center(ts, 1, 1),
    )
    qtbot.mouseMove(canvas, pos=_cell_center(ts, 2, 2))

    # Preview ativo sem alterar ainda a camada
    assert canvas.preview_points == [(1, 1), (2, 1), (2, 2), (1, 2)]
    assert grid[1][1] == 6
    assert grid[2][2] == 6

    qtbot.mouseRelease(canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 2, 2))

    assert canvas.preview_points == []
    for y in (1, 2):
        for x in (1, 2):
            assert grid[y][x] == EMPTY_TILE
    assert grid[3][3] == 6

    assert canvas.undo() is True
    for y in (1, 2):
        for x in (1, 2):
            assert grid[y][x] == 6
    assert canvas.history.can_undo is False

    assert canvas.redo() is True
    for y in (1, 2):
        for x in (1, 2):
            assert grid[y][x] == EMPTY_TILE


def test_eraser_state_cleared_on_tool_layer_or_mode_change(qtbot) -> None:
    """WHEN o usuário troca ferramenta, camada ou modo durante preview da borracha, THEN estado é limpo."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()

    canvas = window.canvas
    ts = canvas.tile_size
    canvas.map_data["camadas"][0]["dados"][1][1] = 5

    # Troca de ferramenta
    window.select_tool("eraser")
    qtbot.mousePress(
        canvas,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.ShiftModifier,
        pos=_cell_center(ts, 1, 1),
    )
    qtbot.mouseMove(canvas, pos=_cell_center(ts, 2, 2))
    assert len(canvas.preview_points) == 4
    canvas.set_tool("pencil")
    assert canvas.preview_points == []
    assert canvas.map_data["camadas"][0]["dados"][1][1] == 5

    # Troca de camada
    canvas.set_tool("eraser")
    qtbot.mousePress(
        canvas,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.ShiftModifier,
        pos=_cell_center(ts, 1, 1),
    )
    qtbot.mouseMove(canvas, pos=_cell_center(ts, 2, 2))
    assert len(canvas.preview_points) == 4
    canvas.set_active_layer(1)
    assert canvas.preview_points == []
    assert canvas.map_data["camadas"][0]["dados"][1][1] == 5

    # Entrada em modo de eventos
    canvas.set_active_layer(0)
    qtbot.mousePress(
        canvas,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.ShiftModifier,
        pos=_cell_center(ts, 1, 1),
    )
    qtbot.mouseMove(canvas, pos=_cell_center(ts, 2, 2))
    assert len(canvas.preview_points) == 4
    canvas.set_event_mode(True)
    assert canvas.preview_points == []
    assert canvas.map_data["camadas"][0]["dados"][1][1] == 5

    # Entrada em modo de colisão
    canvas.set_event_mode(False)
    qtbot.mousePress(
        canvas,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.ShiftModifier,
        pos=_cell_center(ts, 1, 1),
    )
    qtbot.mouseMove(canvas, pos=_cell_center(ts, 2, 2))
    assert len(canvas.preview_points) == 4
    canvas.set_collision_mode(True)
    assert canvas.preview_points == []
    assert canvas.map_data["camadas"][0]["dados"][1][1] == 5


def test_eraser_fast_drag_interpolates_and_shift_rect_clamps_outside_border(qtbot) -> None:
    """Regressão: borracha interpola saltos rápidos de mouse e Shift+arraste limita na borda."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()

    canvas = window.canvas
    ts = canvas.tile_size
    grid = canvas.map_data["camadas"][0]["dados"]
    for y in range(12):
        for x in range(16):
            grid[y][x] = 3

    window.select_tool("eraser")
    qtbot.mousePress(canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 1, 2))
    qtbot.mouseMove(canvas, pos=_cell_center(ts, 6, 2))
    qtbot.mouseRelease(canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 6, 2))

    for x in range(1, 7):
        assert grid[2][x] == EMPTY_TILE
    assert canvas.undo() is True
    for x in range(1, 7):
        assert grid[2][x] == 3

    # Shift + Borracha soltando além da borda direita/inferior apaga até (15, 11)
    outside = QPoint(18 * ts, 14 * ts)
    qtbot.mousePress(
        canvas,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.ShiftModifier,
        pos=_cell_center(ts, 14, 10),
    )
    qtbot.mouseMove(canvas, pos=outside)
    qtbot.mouseRelease(canvas, Qt.MouseButton.LeftButton, pos=outside)

    assert grid[10][14] == EMPTY_TILE
    assert grid[11][15] == EMPTY_TILE
    assert grid[9][13] == 3
