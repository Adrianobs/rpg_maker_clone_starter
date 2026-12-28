"""Testes de UI para o modo Editar Colisão no editor."""

from __future__ import annotations

from copy import deepcopy

from PySide6.QtCore import QPoint, Qt
from pytestqt.qtbot import QtBot

from core.map_data import create_map
from editor.main_window import EditorMainWindow


def _cell_center(tile_size: int, gx: int, gy: int) -> QPoint:
    return QPoint(gx * tile_size + tile_size // 2, gy * tile_size + tile_size // 2)


def test_collision_mode_pencil_eraser_and_rectangle_preserve_layers(qtbot: QtBot) -> None:
    mapa = create_map("ui_col_01", "Mapa Colisão UI", largura=6, altura=5)
    mapa["camadas"][0]["dados"][1][1] = 7
    mapa["camadas"][2]["dados"][2][2] = 3
    camadas_antes = deepcopy(mapa["camadas"])

    window = EditorMainWindow(map_data=mapa)
    qtbot.addWidget(window)
    canvas = window.canvas
    ts = canvas.tile_size

    # Ativa modo Editar Colisão
    window.collision_mode_action.setChecked(True)
    assert canvas.collision_mode is True

    # Lápis em (1, 1)
    window.select_tool("pencil")
    qtbot.mouseClick(canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 1, 1))
    assert canvas.map_data["colisao"][1][1] == 1

    # Retângulo de (2, 2) até (3, 3)
    window.select_tool("rectangle")
    qtbot.mousePress(canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 2, 2))
    qtbot.mouseMove(canvas, pos=_cell_center(ts, 3, 3))
    qtbot.mouseRelease(canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 3, 3))
    assert canvas.map_data["colisao"][2][2] == 1
    assert canvas.map_data["colisao"][2][3] == 1
    assert canvas.map_data["colisao"][3][2] == 1
    assert canvas.map_data["colisao"][3][3] == 1

    # Borracha em (2, 2)
    window.select_tool("eraser")
    qtbot.mouseClick(canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 2, 2))
    assert canvas.map_data["colisao"][2][2] == 0
    assert canvas.map_data["colisao"][3][3] == 1

    # Camadas visuais permaneceram intactas
    assert canvas.map_data["camadas"] == camadas_antes


def test_collision_mode_toolbar_mutual_exclusion_shift_erase_and_undo_redo(qtbot: QtBot) -> None:
    """Regressão: exclusão mútua na toolbar, Shift+borracha em colisão e Ctrl+Z / Ctrl+Y."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()
    canvas = window.canvas
    ts = canvas.tile_size

    # Pinta tile antes de entrar em colisão
    canvas.set_active_tile_id(4)
    qtbot.mouseClick(canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 0, 0))

    # Alternância mútua entre Modo Eventos e Editar Colisão nos QActions da toolbar
    window.event_mode_action.setChecked(True)
    assert window.event_mode_action.isChecked() is True
    assert window.collision_mode_action.isChecked() is False

    window.collision_mode_action.setChecked(True)
    assert window.collision_mode_action.isChecked() is True
    assert window.event_mode_action.isChecked() is False
    assert canvas.event_mode is False

    # Retângulo de colisão (1,1)..(3,2)
    window.select_tool("rectangle")
    qtbot.mousePress(canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 1, 1))
    qtbot.mouseMove(canvas, pos=_cell_center(ts, 3, 2))
    qtbot.mouseRelease(canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 3, 2))
    assert canvas.map_data["colisao"][1][1] == 1
    assert canvas.map_data["colisao"][2][3] == 1

    # Shift + Borracha apaga sub-retângulo (2,1)..(3,2)
    window.select_tool("eraser")
    qtbot.mousePress(
        canvas,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.ShiftModifier,
        pos=_cell_center(ts, 2, 1),
    )
    qtbot.mouseMove(canvas, pos=_cell_center(ts, 3, 2))
    qtbot.mouseRelease(canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 3, 2))
    assert canvas.map_data["colisao"][1][1] == 1
    assert canvas.map_data["colisao"][1][2] == 0
    assert canvas.map_data["colisao"][2][3] == 0

    # Ctrl+Z desfaz primeiro o apagamento de colisão, depois o retângulo de colisão, preservando o tile (0,0)
    qtbot.keyClick(canvas, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    assert canvas.map_data["colisao"][2][3] == 1
    assert canvas.map_data["camadas"][0]["dados"][0][0] == 4

    qtbot.keyClick(canvas, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    assert canvas.map_data["colisao"][1][1] == 0
    assert canvas.map_data["camadas"][0]["dados"][0][0] == 4

    qtbot.keyClick(canvas, Qt.Key.Key_Y, Qt.KeyboardModifier.ControlModifier)
    assert canvas.map_data["colisao"][1][1] == 1
