"""Testes de UI (pytest-qt) para a paleta de colisão direcional no EditorMainWindow."""

from __future__ import annotations

from copy import deepcopy

from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QToolButton

from core.collision import BLOCK_UP, FLAG_DIRECTIONAL
from editor.main_window import EditorMainWindow


def test_collision_palette_toggles_and_paints_directional_code(qtbot) -> None:
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)

    assert window.tileset_palette.isVisible() is True
    assert window.collision_palette.isVisible() is False

    # Ativar Editar Colisão
    window.collision_mode_action.trigger()
    qtbot.wait(20)
    assert window.canvas.collision_mode is True
    assert window.tileset_palette.isVisible() is False
    assert window.collision_palette.isVisible() is True

    # Selecionar código direcional (FLAG_DIRECTIONAL | BLOCK_UP) clicando no botão real
    target_code = FLAG_DIRECTIONAL | BLOCK_UP
    btn = window.collision_palette.findChild(QToolButton, f"collision_btn_{target_code}")
    assert btn is not None
    qtbot.mouseClick(btn, Qt.MouseButton.LeftButton)
    assert window.canvas.active_collision_code == target_code

    # Pintar célula (2, 1) no canvas via mouseClick real
    layers_before = deepcopy(window.canvas.map_data["camadas"])
    ts = window.canvas.tile_size
    click_pos = QPoint(int(2 * ts + ts / 2), int(1 * ts + ts / 2))
    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=click_pos)

    assert window.canvas.map_data["colisao"][1][2] == target_code
    assert window.canvas.map_data["camadas"] == layers_before

    # Desativar Editar Colisão restaura a paleta de tileset
    window.collision_mode_action.trigger()
    qtbot.wait(20)
    assert window.canvas.collision_mode is False
    assert window.tileset_palette.isVisible() is True
    assert window.collision_palette.isVisible() is False
