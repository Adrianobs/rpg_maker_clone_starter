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
    qtbot.mouseDClick(window.canvas, Qt.MouseButton.LeftButton, pos=click_pos)

    assert (2, 1) in window.canvas.events
    assert window.canvas.selected_event_cell == (2, 1)
    assert window.canvas.map_data["camadas"][0]["dados"][1][2] == EMPTY_TILE
    assert window.event_inspector.to_dict()["position"] == [2, 1]


def test_event_mode_select_edit_save_inplace_and_reopen(qtbot) -> None:
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()

    ts = window.canvas.tile_size
    pos_event = QPoint(3 * ts + ts // 2, 2 * ts + ts // 2)
    pos_empty = QPoint(5 * ts + ts // 2, 4 * ts + ts // 2)

    # Prepara mapa com um evento já existente em (3, 2)
    window.canvas.map_data["eventos"] = [
        {
            "id": "npc_mercador",
            "sprite": "assets/sprites/mercador.png",
            "position": [3, 2],
            "direction": "right",
            "move_route": ["left", "wait"],
            "pages": [
                {
                    "condition": {"variable": "ouro", "operator": ">=", "value": 10},
                    "commands": [{"type": "show_message", "text": "Olá!"}],
                }
            ],
        }
    ]
    window.canvas._load_events_from_map_data()

    window.event_mode_action.setChecked(True)
    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=pos_event)

    # Verifica carregamento completo no inspetor sem alterar tiles
    inspector = window.event_inspector
    assert inspector.id_input.text() == "npc_mercador"
    assert inspector.sprite_input.text() == "assets/sprites/mercador.png"
    assert inspector.pos_x_spin.value() == 3
    assert inspector.pos_y_spin.value() == 2
    assert inspector.direction_combo.currentText() == "right"
    assert inspector.route_list.count() == 2
    assert inspector.cond_var_input.text() == "ouro"
    assert inspector.commands_list.count() == 1
    assert window.canvas.map_data["camadas"][0]["dados"][2][3] == EMPTY_TILE

    # Edita propriedades, página e comando e confirma salvamento
    inspector.sprite_input.setText("assets/sprites/mercador_vip.png")
    inspector.direction_combo.setCurrentText("up")
    inspector.cmd_type_combo.setCurrentText("set_variable")
    inspector.cmd_target_input.setText("visitou_mercador")
    inspector.cmd_value_input.setText("true")
    qtbot.mouseClick(inspector.add_cmd_button, Qt.MouseButton.LeftButton)
    qtbot.mouseClick(inspector.save_button, Qt.MouseButton.LeftButton)

    # Quantidade de eventos na mesma célula permanece 1 (atualização in-place)
    eventos_na_celula = [
        ev for ev in window.canvas.map_data["eventos"] if ev.get("position") == [3, 2]
    ]
    assert len(eventos_na_celula) == 1
    assert eventos_na_celula[0]["sprite"] == "assets/sprites/mercador_vip.png"
    assert eventos_na_celula[0]["direction"] == "up"
    assert len(eventos_na_celula[0]["pages"][0]["commands"]) == 2

    # Alterna para célula vazia: campos devem ser limpos/repopulados com segurança
    qtbot.mouseDClick(window.canvas, Qt.MouseButton.LeftButton, pos=pos_empty)
    assert inspector.id_input.text() == "event_5_4"
    assert inspector.sprite_input.text() == ""
    assert inspector.route_list.count() == 0
    assert inspector.cond_var_input.text() == ""
    assert inspector.cmd_target_input.text() == ""
    assert inspector.cmd_value_input.text() == ""
    assert inspector.commands_list.count() == 0

    # Reabre o evento (3, 2) e confirma valores atualizados
    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=pos_event)
    assert inspector.id_input.text() == "npc_mercador"
    assert inspector.sprite_input.text() == "assets/sprites/mercador_vip.png"
    assert inspector.direction_combo.currentText() == "up"
    assert inspector.commands_list.count() == 2


def test_event_inspector_prevents_phantom_event_and_protects_occupied_cell(qtbot) -> None:
    """Regressão: sem seleção não cria evento fantasma e mover posição não apaga outro evento."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()
    ts = window.canvas.tile_size

    # Antes de selecionar evento, inspetor fica desabilitado e mapa não tem eventos fantasmas
    assert window.event_inspector.isEnabled() is False
    assert window.canvas.map_data["eventos"] == []

    # Cria dois eventos distintos em (1, 2) e (2, 2)
    window.event_mode_action.setChecked(True)
    qtbot.mouseDClick(
        window.canvas,
        Qt.MouseButton.LeftButton,
        pos=QPoint(1 * ts + ts // 2, 2 * ts + ts // 2),
    )
    window.event_inspector.id_input.setText("ev_a")
    qtbot.mouseClick(window.event_inspector.save_button, Qt.MouseButton.LeftButton)

    qtbot.mouseDClick(
        window.canvas,
        Qt.MouseButton.LeftButton,
        pos=QPoint(2 * ts + ts // 2, 2 * ts + ts // 2),
    )
    window.event_inspector.id_input.setText("ev_b")
    qtbot.mouseClick(window.event_inspector.save_button, Qt.MouseButton.LeftButton)

    # Seleciona ev_a em (1, 2) e tenta movê-lo para (2, 2) já ocupado por ev_b
    qtbot.mouseClick(
        window.canvas,
        Qt.MouseButton.LeftButton,
        pos=QPoint(1 * ts + ts // 2, 2 * ts + ts // 2),
    )
    window.event_inspector.pos_x_spin.setValue(2)
    qtbot.mouseClick(window.event_inspector.save_button, Qt.MouseButton.LeftButton)

    assert window.canvas.events[(1, 2)]["id"] == "ev_a"
    assert window.canvas.events[(2, 2)]["id"] == "ev_b"
    assert len(window.canvas.map_data["eventos"]) == 2


def test_layer_panel_syncs_visibility_opacity_and_lock_into_map_data(qtbot) -> None:
    """Regressão: controles do LayerPanel gravam visivel, opacidade e travada em map_data."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()

    window.layer_panel.layer_list.setCurrentRow(2)
    window.layer_panel.visible_checkbox.setChecked(False)
    window.layer_panel.opacity_slider.setValue(60)
    window.layer_panel.locked_checkbox.setChecked(True)

    camada_2 = window.canvas.map_data["camadas"][2]
    assert camada_2["visivel"] is False
    assert camada_2["opacidade"] == 0.6
    assert camada_2["travada"] is True
