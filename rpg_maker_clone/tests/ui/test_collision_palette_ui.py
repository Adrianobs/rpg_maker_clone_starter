"""Testes de UI (pytest-qt) para a paleta de colisão direcional no EditorMainWindow."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QToolButton

from core.collision import BLOCK_UP, FLAG_DIRECTIONAL
from editor.main_window import EditorMainWindow


def _save_png(path: Path, width: int, height: int) -> Path:
    img = QImage(width, height, QImage.Format.Format_ARGB32)
    img.fill(QColor(60, 120, 180))
    assert img.save(str(path), "PNG")
    return path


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


def test_collision_exit_undo_redo_and_load_tileset_preserve_thematic_paths(
    qtbot,
    tmp_path: Path,
) -> None:
    """Sair de Editar Colisão, undo/redo e load_tileset_file preservam tileset_path e autotile_path."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)

    ts = window.canvas.tile_size
    thematic_ts = _save_png(tmp_path / "tematico_ts.png", ts * 4, ts * 2)
    thematic_at = _save_png(tmp_path / "tematico_at.png", ts * 4, ts * 4)

    window.configure_map(
        map_id=window.active_map_id,
        nome="Temático",
        largura=8,
        altura=6,
        tileset_path=str(thematic_ts),
        autotile_path=str(thematic_at),
    )

    # 1) Ativar e desativar Editar Colisão preserva paths temáticos
    window.collision_mode_action.trigger()
    window.collision_mode_action.trigger()
    assert window.canvas.map_data["tileset_path"] == str(thematic_ts)
    assert window.canvas.map_data["autotile_path"] == str(thematic_at)
    assert window.tileset_palette.is_fallback is False

    # 2) Pintar + Ctrl+Z / Ctrl+Y preserva paths temáticos
    window.canvas.set_active_tile_id(1)
    qtbot.mouseClick(
        window.canvas,
        Qt.MouseButton.LeftButton,
        pos=QPoint(ts + ts // 2, ts + ts // 2),
    )
    window.canvas.setFocus()
    qtbot.keyClick(window.canvas, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    assert window.canvas.map_data["tileset_path"] == str(thematic_ts)
    assert window.canvas.map_data["autotile_path"] == str(thematic_at)
    qtbot.keyClick(window.canvas, Qt.Key.Key_Y, Qt.KeyboardModifier.ControlModifier)
    assert window.canvas.map_data["tileset_path"] == str(thematic_ts)
    assert window.canvas.map_data["autotile_path"] == str(thematic_at)

    # 3) Recarregar via load_tileset_file preserva metadados configurados
    assert window.load_tileset_file(thematic_ts) is True
    assert window.canvas.map_data["tileset_path"] == str(thematic_ts)
    assert window.canvas.map_data["autotile_path"] == str(thematic_at)


def test_autotile_enabled_with_common_tile_0_to_31_does_not_corrupt_neighbors(qtbot) -> None:
    """Autotile ligado com tile comum 0..31 pinta o tile comum sem acionar bitmask legado."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)

    canvas = window.canvas
    ts = canvas.tile_size
    window.autotile_action.setChecked(True)
    canvas.set_active_tile_id(0)

    qtbot.mouseClick(canvas, Qt.MouseButton.LeftButton, pos=QPoint(ts + ts // 2, ts + ts // 2))
    qtbot.mouseClick(
        canvas,
        Qt.MouseButton.LeftButton,
        pos=QPoint(2 * ts + ts // 2, ts + ts // 2),
    )

    grid = canvas.map_data["camadas"][0]["dados"]
    assert grid[1][1] == 0
    assert grid[1][2] == 0
