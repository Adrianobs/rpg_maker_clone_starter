"""Testes de UI com pytest-qt para o diálogo de redimensionamento de mapa."""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QDialog
from pytestqt.qtbot import QtBot

from core.map_data import create_map, validate_map_data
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


def test_default_editor_window_resize_syncs_canvas_minimap_events_and_undo_redo(
    qtbot: QtBot,
    monkeypatch,
) -> None:
    """Regressão real: EditorMainWindow() padrão redimensiona sem ValidationError e suporta Ctrl+Z/Y."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)

    canvas = window.canvas
    ts = canvas.tile_size
    map_ref = canvas.map_data
    validate_map_data(map_ref)

    # Pinta tile em (10, 8) e cria eventos em (2, 2) e (12, 10)
    canvas.set_active_tile_id(4)
    qtbot.mouseClick(
        canvas,
        Qt.MouseButton.LeftButton,
        pos=QPoint(10 * ts + ts // 2, 8 * ts + ts // 2),
    )
    window.event_mode_action.setChecked(True)
    qtbot.mouseDClick(
        canvas,
        Qt.MouseButton.LeftButton,
        pos=QPoint(2 * ts + ts // 2, 2 * ts + ts // 2),
    )
    qtbot.mouseDClick(
        canvas,
        Qt.MouseButton.LeftButton,
        pos=QPoint(12 * ts + ts // 2, 10 * ts + ts // 2),
    )
    assert window.event_inspector.isEnabled() is True

    # 1) Reduz mapa padrão (16x12) -> (6x5) via diálogo real acionado na toolbar
    def shrink_exec(self: ResizeMapDialog) -> int:
        self.width_spin.setValue(6)
        self.height_spin.setValue(5)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(ResizeMapDialog, "exec", shrink_exec)
    window.resize_map_action.trigger()

    # Mesma referência de dicionário preservada entre canvas e minimapa
    assert canvas.map_data is map_ref
    assert window.minimap.map_data is map_ref
    assert (canvas.map_data["largura"], canvas.map_data["altura"]) == (6, 5)
    assert canvas.width() == 6 * ts
    assert canvas.height() == 5 * ts
    # Evento dentro (2, 2) mantido; evento fora (12, 10) podado e inspetor desabilitado
    assert (2, 2) in canvas.events
    assert (12, 10) not in canvas.events
    assert canvas.selected_event_cell is None
    assert window.event_inspector.isEnabled() is False

    # 2) Expande para (60x50) -> minimapa reduz viewport (< 1.0) e responde ao scroll
    def expand_exec(self: ResizeMapDialog) -> int:
        self.width_spin.setValue(60)
        self.height_spin.setValue(50)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(ResizeMapDialog, "exec", expand_exec)
    window.resize_map_action.trigger()

    assert canvas.width() == 60 * ts
    assert canvas.height() == 50 * ts
    assert window.minimap.viewport_rect.width() < 1.0
    hbar = window.canvas_scroll.horizontalScrollBar()
    if hbar.maximum() > 0:
        hbar.setValue(min(200, hbar.maximum()))
        assert window.minimap.viewport_rect.x() > 0.0

    # 3) Desfaz ambos os redimensionamentos via Ctrl+Z real no canvas e refaz via Ctrl+Y
    canvas.setFocus()
    qtbot.keyClick(canvas, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    assert (canvas.map_data["largura"], canvas.map_data["altura"]) == (6, 5)
    assert canvas.width() == 6 * ts

    qtbot.keyClick(canvas, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    assert (canvas.map_data["largura"], canvas.map_data["altura"]) == (16, 12)
    assert canvas.map_data["camadas"][0]["dados"][8][10] == 4
    assert (12, 10) in canvas.events

    qtbot.keyClick(canvas, Qt.Key.Key_Y, Qt.KeyboardModifier.ControlModifier)
    assert (canvas.map_data["largura"], canvas.map_data["altura"]) == (6, 5)


def test_unified_map_config_dialog_flushes_event_and_syncs_all_panels(
    qtbot: QtBot,
    monkeypatch,
) -> None:
    """Fluxo unificado via MapConfigDialog faz flush do EventInspector e sincroniza todos os painéis."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)

    canvas = window.canvas
    ts = canvas.tile_size
    window.event_mode_action.setChecked(True)
    qtbot.mouseDClick(
        canvas,
        Qt.MouseButton.LeftButton,
        pos=QPoint(1 * ts + ts // 2, 1 * ts + ts // 2),
    )
    window.event_inspector.sprite_input.setFocus()
    window.event_inspector.sprite_input.setText("assets/sprites/guarda.png")

    def fake_exec(self: ResizeMapDialog) -> int:
        self.name_edit.setText("Mapa Unificado")
        self.width_spin.setValue(10)
        self.height_spin.setValue(8)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(ResizeMapDialog, "exec", fake_exec)
    window.configure_map_action.trigger()

    assert window.maps[window.active_map_id] is canvas.map_data
    assert window.minimap.map_data is canvas.map_data
    assert (canvas.map_data["largura"], canvas.map_data["altura"]) == (10, 8)
    assert canvas.map_data["nome"] == "Mapa Unificado"
    assert canvas.events[(1, 1)]["sprite"] == "assets/sprites/guarda.png"
    assert len(window.layer_panel.layers) == len(canvas.map_data["camadas"])
    assert window.event_inspector.pos_x_spin.maximum() == 9
    assert window.event_inspector.pos_y_spin.maximum() == 7
