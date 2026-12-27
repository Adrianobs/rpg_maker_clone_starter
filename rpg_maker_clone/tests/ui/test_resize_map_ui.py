"""Testes de UI com pytest-qt para o diálogo de redimensionamento de mapa."""

from __future__ import annotations

from PySide6.QtWidgets import QDialog
from pytestqt.qtbot import QtBot

from core.map_data import create_map
from editor.main_window import EditorMainWindow, ResizeMapDialog


def test_confirm_resize_map_dialog_updates_map_and_canvas(
    qtbot: QtBot,
    monkeypatch,
) -> None:
    mapa = create_map("ui1", "Mapa UI", largura=4, altura=3)
    mapa["camadas"][0]["dados"][1][2] = 5

    window = EditorMainWindow(map_data=mapa)
    qtbot.addWidget(window)
    window.show()

    def fake_exec(self: ResizeMapDialog) -> int:
        self.width_spin.setValue(6)
        self.height_spin.setValue(5)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(ResizeMapDialog, "exec", fake_exec)

    window.resize_map_action.trigger()

    assert window.canvas.map_data["largura"] == 6
    assert window.canvas.map_data["altura"] == 5
    assert window.canvas.map_data["camadas"][0]["dados"][1][2] == 5
    assert window.canvas.map_data["camadas"][0]["dados"][4][5] == -1
    assert window.canvas.minimumWidth() == 6 * window.canvas.tile_size
    assert window.canvas.minimumHeight() == 5 * window.canvas.tile_size


def test_cancel_resize_map_dialog_keeps_map_unchanged(
    qtbot: QtBot,
    monkeypatch,
) -> None:
    mapa = create_map("ui2", "Mapa UI Cancel", largura=4, altura=3)
    mapa["camadas"][2]["dados"][0][1] = 9

    window = EditorMainWindow(map_data=mapa)
    qtbot.addWidget(window)
    window.show()

    def fake_exec(self: ResizeMapDialog) -> int:
        self.width_spin.setValue(10)
        self.height_spin.setValue(10)
        return QDialog.DialogCode.Rejected

    monkeypatch.setattr(ResizeMapDialog, "exec", fake_exec)

    window.resize_map_action.trigger()

    assert window.canvas.map_data["largura"] == 4
    assert window.canvas.map_data["altura"] == 3
    assert window.canvas.map_data["camadas"][2]["dados"][0][1] == 9
    assert window.canvas.minimumWidth() == 4 * window.canvas.tile_size
    assert window.canvas.minimumHeight() == 3 * window.canvas.tile_size
