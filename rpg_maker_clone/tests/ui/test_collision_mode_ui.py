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
