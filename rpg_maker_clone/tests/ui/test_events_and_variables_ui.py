"""Testes de interface para eventos e variáveis usando pytest-qt."""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt

from core.drawing_tools import EMPTY_TILE
from core.variables import VariableStore
from editor.event_inspector import EventInspector
from editor.main_window import EditorMainWindow
from editor.variables_dialog import VariablesDialog


def test_variables_dialog_create_and_filter_by_type(qtbot) -> None:
    store = VariableStore()
    dialog = VariablesDialog(store=store)
    qtbot.addWidget(dialog)

    dialog.name_input.setText("ouro")
    dialog.type_combo.setCurrentText("int")
    dialog.value_input.setText("50")
    qtbot.mouseClick(dialog.create_button, Qt.MouseButton.LeftButton)

    dialog.name_input.setText("tem_chave")
    dialog.type_combo.setCurrentText("bool")
    dialog.value_input.setText("true")
    qtbot.mouseClick(dialog.create_button, Qt.MouseButton.LeftButton)

    assert dialog.table.rowCount() == 2

    dialog.type_filter.setCurrentText("bool")
    assert dialog.table.rowCount() == 1
    assert dialog.table.item(0, 0).text() == "tem_chave"


def test_event_inspector_adds_nocode_variable_command(qtbot) -> None:
    inspector = EventInspector()
    qtbot.addWidget(inspector)

    inspector.cmd_type_combo.setCurrentText("set_variable")
    inspector.cmd_target_input.setText("ouro")
    inspector.cmd_value_input.setText("100")
    qtbot.mouseClick(inspector.add_cmd_button, Qt.MouseButton.LeftButton)

    data = inspector.to_dict()
    commands = data["pages"][0]["commands"]
    assert len(commands) == 1
    assert commands[0] == {"type": "set_variable", "variable": "ouro", "value": 100}


def test_event_mode_creates_event_without_altering_tiles(qtbot) -> None:
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()

    window.event_mode_action.setChecked(True)
    ts = window.canvas.tile_size
    click_pos = QPoint(2 * ts + ts // 2, 1 * ts + ts // 2)
    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=click_pos)

    assert (2, 1) in window.canvas.events
    assert window.canvas.selected_event_cell == (2, 1)
    assert window.canvas.map_data["camadas"][0]["dados"][1][2] == EMPTY_TILE
    assert window.event_inspector.to_dict()["position"] == [2, 1]
