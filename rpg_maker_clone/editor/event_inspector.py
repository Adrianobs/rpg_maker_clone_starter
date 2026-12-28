"""Inspetor visual de eventos e construtor no-code de páginas e comandos JSON."""

from __future__ import annotations

import json
from copy import deepcopy
from typing import Any

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

DIRECTIONS: tuple[str, ...] = ("down", "up", "left", "right")
MOVE_STEPS: tuple[str, ...] = ("up", "down", "left", "right", "wait")
CONDITION_OPERATORS: tuple[str, ...] = ("==", "!=", ">", ">=", "<", "<=")
COMMAND_TYPES: tuple[str, ...] = (
    "set_variable",
    "add_variable",
    "show_message",
    "move",
    "wait",
)


def parse_literal_value(raw_text: str) -> Any:
    """Converte texto livre do formulário para valor JSON tipado (int, float, bool, list ou str)."""
    text = raw_text.strip()
    if not text:
        return ""
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return raw_text


def default_event(event_id: str = "event_1", x: int = 0, y: int = 0) -> dict[str, Any]:
    """Retorna a estrutura padrão serializável em JSON para um evento."""
    return {
        "id": event_id,
        "sprite": "",
        "position": [x, y],
        "direction": "down",
        "move_route": [],
        "pages": [
            {
                "condition": None,
                "commands": [],
            }
        ],
    }


def _format_command(command: dict[str, Any]) -> str:
    return json.dumps(command, ensure_ascii=False)


class EventInspector(QWidget):
    """Painel PySide6 para editar sprite, posição, direção, rota, páginas e comandos JSON."""

    event_changed = Signal(dict)

    def __init__(
        self,
        event_data: dict[str, Any] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._updating_ui = False
        self._event: dict[str, Any] = deepcopy(event_data) if event_data else default_event()
        self._build_ui()
        self.load_event(self._event)

    def _build_ui(self) -> None:
        root_layout = QVBoxLayout(self)

        # Propriedades básicas do evento
        props_group = QGroupBox("Propriedades do Evento")
        props_form = QFormLayout(props_group)

        self.id_input = QLineEdit()
        self.id_input.editingFinished.connect(self._sync_properties)
        props_form.addRow("ID:", self.id_input)

        self.sprite_input = QLineEdit()
        self.sprite_input.setPlaceholderText("ex: assets/sprites/npc_01.png")
        self.sprite_input.editingFinished.connect(self._sync_properties)
        props_form.addRow("Sprite:", self.sprite_input)

        pos_layout = QHBoxLayout()
        self.pos_x_spin = QSpinBox()
        self.pos_x_spin.setRange(0, 9999)
        self.pos_x_spin.editingFinished.connect(self._sync_properties)
        self.pos_y_spin = QSpinBox()
        self.pos_y_spin.setRange(0, 9999)
        self.pos_y_spin.editingFinished.connect(self._sync_properties)
        pos_layout.addWidget(QLabel("X:"))
        pos_layout.addWidget(self.pos_x_spin)
        pos_layout.addWidget(QLabel("Y:"))
        pos_layout.addWidget(self.pos_y_spin)
        props_form.addRow("Posição inicial:", pos_layout)

        self.direction_combo = QComboBox()
        self.direction_combo.addItems(DIRECTIONS)
        self.direction_combo.currentTextChanged.connect(self._sync_properties)
        props_form.addRow("Direção:", self.direction_combo)
        root_layout.addWidget(props_group)

        # Rota de movimento manual
        route_group = QGroupBox("Rota de Movimento")
        route_layout = QVBoxLayout(route_group)
        route_controls = QHBoxLayout()
        self.route_step_combo = QComboBox()
        self.route_step_combo.addItems(MOVE_STEPS)
        route_controls.addWidget(self.route_step_combo)

        self.add_step_button = QPushButton("Adicionar passo")
        self.add_step_button.clicked.connect(self._add_route_step)
        route_controls.addWidget(self.add_step_button)

        self.remove_step_button = QPushButton("Remover passo")
        self.remove_step_button.clicked.connect(self._remove_route_step)
        route_controls.addWidget(self.remove_step_button)
        route_layout.addLayout(route_controls)

        self.route_list = QListWidget()
        self.route_list.setMaximumHeight(90)
        route_layout.addWidget(self.route_list)
        root_layout.addWidget(route_group)

        # Páginas condicionais
        pages_group = QGroupBox("Páginas Condicionais")
        pages_layout = QVBoxLayout(pages_group)

        page_bar = QHBoxLayout()
        self.page_combo = QComboBox()
        self.page_combo.currentIndexChanged.connect(self._on_page_selected)
        page_bar.addWidget(self.page_combo)

        self.add_page_button = QPushButton("Nova página")
        self.add_page_button.clicked.connect(self._add_page)
        page_bar.addWidget(self.add_page_button)

        self.remove_page_button = QPushButton("Remover página")
        self.remove_page_button.clicked.connect(self._remove_page)
        page_bar.addWidget(self.remove_page_button)
        pages_layout.addLayout(page_bar)

        cond_layout = QHBoxLayout()
        cond_layout.addWidget(QLabel("Se variável:"))
        self.cond_var_input = QLineEdit()
        self.cond_var_input.setPlaceholderText("opcional")
        self.cond_var_input.editingFinished.connect(self._sync_condition)
        cond_layout.addWidget(self.cond_var_input)

        self.cond_op_combo = QComboBox()
        self.cond_op_combo.addItems(CONDITION_OPERATORS)
        self.cond_op_combo.currentTextChanged.connect(self._sync_condition)
        cond_layout.addWidget(self.cond_op_combo)

        self.cond_val_input = QLineEdit()
        self.cond_val_input.setPlaceholderText("valor (JSON)")
        self.cond_val_input.editingFinished.connect(self._sync_condition)
        cond_layout.addWidget(self.cond_val_input)
        pages_layout.addLayout(cond_layout)

        # Construtor visual de comandos JSON (no-code)
        pages_layout.addWidget(QLabel("Comandos da página (JSON no-code):"))
        cmd_builder = QHBoxLayout()
        self.cmd_type_combo = QComboBox()
        self.cmd_type_combo.addItems(COMMAND_TYPES)
        cmd_builder.addWidget(self.cmd_type_combo)

        self.cmd_target_input = QLineEdit()
        self.cmd_target_input.setPlaceholderText("variável / alvo / direção")
        cmd_builder.addWidget(self.cmd_target_input)

        self.cmd_value_input = QLineEdit()
        self.cmd_value_input.setPlaceholderText("valor / texto / passos")
        cmd_builder.addWidget(self.cmd_value_input)

        self.add_cmd_button = QPushButton("Adicionar comando")
        self.add_cmd_button.clicked.connect(self._add_command)
        cmd_builder.addWidget(self.add_cmd_button)
        pages_layout.addLayout(cmd_builder)

        self.commands_list = QListWidget()
        self.commands_list.currentRowChanged.connect(self._on_command_row_selected)
        pages_layout.addWidget(self.commands_list)

        self.remove_cmd_button = QPushButton("Remover comando selecionado")
        self.remove_cmd_button.clicked.connect(self._remove_command)
        pages_layout.addWidget(self.remove_cmd_button)

        root_layout.addWidget(pages_group)

        self.save_button = QPushButton("Salvar evento")
        self.save_button.clicked.connect(self.save_event)
        root_layout.addWidget(self.save_button)

    def load_event(self, event_data: dict[str, Any]) -> None:
        """Carrega os dados de um evento no inspetor."""
        self._updating_ui = True
        try:
            self._event = deepcopy(event_data)
            self._event.setdefault("id", "event_1")
            self._event.setdefault("sprite", "")
            self._event.setdefault("position", [0, 0])
            self._event.setdefault("direction", "down")
            self._event.setdefault("move_route", [])
            if not self._event.get("pages"):
                self._event["pages"] = [{"condition": None, "commands": []}]

            self.id_input.setText(str(self._event["id"]))
            self.sprite_input.setText(str(self._event["sprite"]))
            pos = self._event["position"]
            self.pos_x_spin.setValue(int(pos[0]) if len(pos) > 0 else 0)
            self.pos_y_spin.setValue(int(pos[1]) if len(pos) > 1 else 0)
            self.direction_combo.setCurrentText(str(self._event["direction"]))

            self.route_step_combo.setCurrentIndex(0)
            self.route_list.clear()
            for step in self._event["move_route"]:
                self.route_list.addItem(str(step))

            self.cmd_type_combo.setCurrentIndex(0)
            self.cmd_target_input.clear()
            self.cmd_value_input.clear()

            self._refresh_page_combo(0)
        finally:
            self._updating_ui = False

    def set_map_bounds(self, width: int, height: int) -> None:
        """Restringe os spinboxes de posição X/Y às dimensões válidas do mapa."""
        prev = self._updating_ui
        self._updating_ui = True
        try:
            self.pos_x_spin.setRange(0, max(0, width - 1))
            self.pos_y_spin.setRange(0, max(0, height - 1))
        finally:
            self._updating_ui = prev

    def flush_pending_edits(self) -> dict[str, Any]:
        """Sincroniza campos em edição sem depender de perda de foco antes de salvar/testar."""
        before = deepcopy(self._event)
        self._event["id"] = self.id_input.text().strip() or "event_1"
        self._event["sprite"] = self.sprite_input.text().strip()
        self._event["position"] = [self.pos_x_spin.value(), self.pos_y_spin.value()]
        self._event["direction"] = self.direction_combo.currentText()
        page = self._current_page()
        if page is not None:
            var_name = self.cond_var_input.text().strip()
            if not var_name:
                page["condition"] = None
            else:
                page["condition"] = {
                    "variable": var_name,
                    "operator": self.cond_op_combo.currentText(),
                    "value": parse_literal_value(self.cond_val_input.text()),
                }
        if self._event != before:
            self._emit_changed()
        return self.to_dict()

    def save_event(self) -> dict[str, Any]:
        """Sincroniza os campos atuais e emite ``event_changed`` para salvamento in-place."""
        self._event["id"] = self.id_input.text().strip() or "event_1"
        self._event["sprite"] = self.sprite_input.text().strip()
        self._event["position"] = [self.pos_x_spin.value(), self.pos_y_spin.value()]
        self._event["direction"] = self.direction_combo.currentText()
        page = self._current_page()
        if page is not None:
            var_name = self.cond_var_input.text().strip()
            if not var_name:
                page["condition"] = None
            else:
                page["condition"] = {
                    "variable": var_name,
                    "operator": self.cond_op_combo.currentText(),
                    "value": parse_literal_value(self.cond_val_input.text()),
                }
        data = self.to_dict()
        self._emit_changed()
        return data

    def to_dict(self) -> dict[str, Any]:
        """Retorna uma cópia serializável em JSON do evento atual."""
        return deepcopy(self._event)

    def _emit_changed(self) -> None:
        if not self._updating_ui:
            self.event_changed.emit(self.to_dict())

    def _sync_properties(self) -> None:
        if self._updating_ui:
            return
        self._event["id"] = self.id_input.text().strip() or "event_1"
        self._event["sprite"] = self.sprite_input.text().strip()
        self._event["position"] = [self.pos_x_spin.value(), self.pos_y_spin.value()]
        self._event["direction"] = self.direction_combo.currentText()
        self._emit_changed()

    def _add_route_step(self) -> None:
        step = self.route_step_combo.currentText()
        self._event["move_route"].append(step)
        self.route_list.addItem(step)
        self._emit_changed()

    def _remove_route_step(self) -> None:
        row = self.route_list.currentRow()
        if row < 0:
            return
        self._event["move_route"].pop(row)
        self.route_list.takeItem(row)
        self._emit_changed()

    def _current_page(self) -> dict[str, Any] | None:
        index = self.page_combo.currentIndex()
        pages = self._event.get("pages", [])
        if 0 <= index < len(pages):
            return pages[index]
        return None

    def _refresh_page_combo(self, target_index: int) -> None:
        self.page_combo.clear()
        for idx in range(len(self._event["pages"])):
            self.page_combo.addItem(f"Página {idx + 1}")
        clamped = max(0, min(target_index, len(self._event["pages"]) - 1))
        self.page_combo.setCurrentIndex(clamped)
        self._load_page_widgets(clamped)

    def _on_page_selected(self, index: int) -> None:
        if self._updating_ui or index < 0:
            return
        self._load_page_widgets(index)

    def _load_page_widgets(self, index: int) -> None:
        prev = self._updating_ui
        self._updating_ui = True
        try:
            pages = self._event["pages"]
            if not (0 <= index < len(pages)):
                return
            page = pages[index]
            cond = page.get("condition")
            if isinstance(cond, dict) and cond.get("variable"):
                self.cond_var_input.setText(str(cond["variable"]))
                self.cond_op_combo.setCurrentText(str(cond.get("operator", "==")))
                self.cond_val_input.setText(json.dumps(cond.get("value"), ensure_ascii=False))
            else:
                self.cond_var_input.clear()
                self.cond_op_combo.setCurrentIndex(0)
                self.cond_val_input.clear()

            self.commands_list.clear()
            for cmd in page.get("commands", []):
                self.commands_list.addItem(_format_command(cmd))
        finally:
            self._updating_ui = prev

    def _add_page(self) -> None:
        self._event["pages"].append({"condition": None, "commands": []})
        self._refresh_page_combo(len(self._event["pages"]) - 1)
        self._emit_changed()

    def _remove_page(self) -> None:
        if len(self._event["pages"]) <= 1:
            return
        index = self.page_combo.currentIndex()
        if index < 0:
            return
        self._event["pages"].pop(index)
        self._refresh_page_combo(max(0, index - 1))
        self._emit_changed()

    def _sync_condition(self) -> None:
        if self._updating_ui:
            return
        page = self._current_page()
        if page is None:
            return
        var_name = self.cond_var_input.text().strip()
        if not var_name:
            page["condition"] = None
        else:
            page["condition"] = {
                "variable": var_name,
                "operator": self.cond_op_combo.currentText(),
                "value": parse_literal_value(self.cond_val_input.text()),
            }
        self._emit_changed()

    def _add_command(self) -> None:
        page = self._current_page()
        if page is None:
            return
        cmd_type = self.cmd_type_combo.currentText()
        target = self.cmd_target_input.text().strip()
        raw_value = self.cmd_value_input.text()

        command: dict[str, Any] = {"type": cmd_type}
        if cmd_type in ("set_variable", "add_variable"):
            command["variable"] = target
            command["value"] = parse_literal_value(raw_value)
        elif cmd_type == "show_message":
            command["text"] = raw_value
        elif cmd_type == "move":
            command["direction"] = target or "down"
            value = parse_literal_value(raw_value)
            command["steps"] = int(value) if isinstance(value, (int, float)) else 1
        elif cmd_type == "wait":
            value = parse_literal_value(raw_value)
            command["seconds"] = float(value) if isinstance(value, (int, float)) else 0.0

        page.setdefault("commands", []).append(command)
        self.commands_list.addItem(_format_command(command))
        self._emit_changed()

    def _on_command_row_selected(self, row: int) -> None:
        if self._updating_ui or row < 0:
            return
        page = self._current_page()
        if page is None:
            return
        commands = page.get("commands", [])
        if not (0 <= row < len(commands)):
            return
        cmd = commands[row]
        prev = self._updating_ui
        self._updating_ui = True
        try:
            cmd_type = str(cmd.get("type", COMMAND_TYPES[0]))
            if cmd_type in COMMAND_TYPES:
                self.cmd_type_combo.setCurrentText(cmd_type)
            if cmd_type in ("set_variable", "add_variable"):
                self.cmd_target_input.setText(str(cmd.get("variable", "")))
                self.cmd_value_input.setText(json.dumps(cmd.get("value"), ensure_ascii=False))
            elif cmd_type == "show_message":
                self.cmd_target_input.clear()
                self.cmd_value_input.setText(str(cmd.get("text", "")))
            elif cmd_type == "move":
                self.cmd_target_input.setText(str(cmd.get("direction", "down")))
                self.cmd_value_input.setText(str(cmd.get("steps", 1)))
            elif cmd_type == "wait":
                self.cmd_target_input.clear()
                self.cmd_value_input.setText(str(cmd.get("seconds", 0.0)))
        finally:
            self._updating_ui = prev

    def _remove_command(self) -> None:
        page = self._current_page()
        row = self.commands_list.currentRow()
        if page is None or row < 0:
            return
        page["commands"].pop(row)
        self.commands_list.takeItem(row)
        self._emit_changed()
