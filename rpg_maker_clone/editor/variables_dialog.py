"""Diálogo PySide6 para gerenciamento global de variáveis tipadas."""

from __future__ import annotations

import json
from typing import Any

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.variables import SUPPORTED_TYPES, VariableStore, validate_value_type

_FILTER_ALL = "Todos"


def parse_variable_value(tipo: str, raw_text: str) -> Any:
    """Converte o texto digitado pelo usuário para o tipo declarado."""
    text = raw_text.strip()
    if tipo == "int":
        return int(text) if text else 0
    if tipo == "float":
        return float(text) if text else 0.0
    if tipo == "str":
        return raw_text
    if tipo == "bool":
        lowered = text.lower()
        if lowered in ("true", "1", "sim", "yes"):
            return True
        if lowered in ("false", "0", "não", "nao", "no", ""):
            return False
        raise ValueError("Use 'true' ou 'false' para variáveis do tipo bool.")
    if tipo == "list":
        if not text:
            return []
        parsed = json.loads(text)
        if not isinstance(parsed, list):
            raise ValueError("Use um array JSON válido para variáveis do tipo list.")
        return parsed
    raise ValueError(f"Tipo de variável não suportado: {tipo!r}.")


def format_variable_value(valor: Any) -> str:
    """Formata o valor de uma variável para exibição na tabela."""
    if isinstance(valor, list):
        return json.dumps(valor, ensure_ascii=False)
    if isinstance(valor, bool):
        return "true" if valor else "false"
    return str(valor)


class VariablesDialog(QDialog):
    """Gerenciador visual de variáveis globais integrado a `VariableStore`."""

    variables_changed = Signal()

    def __init__(
        self,
        store: VariableStore | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Gerenciador de Variáveis")
        self.resize(620, 440)
        self._store = store if store is not None else VariableStore()

        self._build_ui()
        self.refresh_table()

    @property
    def store(self) -> VariableStore:
        """Retorna o `VariableStore` gerenciado pelo diálogo."""
        return self._store

    def _build_ui(self) -> None:
        root_layout = QVBoxLayout(self)

        # Barra de filtros
        filter_layout = QHBoxLayout()
        filter_layout.addWidget(QLabel("Filtrar nome:"))
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Digite para filtrar por nome...")
        self.search_input.textChanged.connect(self.refresh_table)
        filter_layout.addWidget(self.search_input)

        filter_layout.addWidget(QLabel("Tipo:"))
        self.type_filter = QComboBox()
        self.type_filter.addItem(_FILTER_ALL)
        for tipo in SUPPORTED_TYPES:
            self.type_filter.addItem(tipo)
        self.type_filter.currentTextChanged.connect(self.refresh_table)
        filter_layout.addWidget(self.type_filter)
        root_layout.addLayout(filter_layout)

        # Tabela de variáveis
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Nome", "Tipo", "Valor"])
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.itemSelectionChanged.connect(self._on_selection_changed)
        root_layout.addWidget(self.table)

        # Formulário de criação / edição
        form_layout = QFormLayout()
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("ex: ouro, pontuacao, tem_chave")
        form_layout.addRow("Nome:", self.name_input)

        self.type_combo = QComboBox()
        for tipo in SUPPORTED_TYPES:
            self.type_combo.addItem(tipo)
        form_layout.addRow("Tipo:", self.type_combo)

        self.value_input = QLineEdit()
        self.value_input.setPlaceholderText("Valor inicial (ex: 10, 1.5, texto, true, [1, 2])")
        form_layout.addRow("Valor:", self.value_input)
        root_layout.addLayout(form_layout)

        # Ações
        actions_layout = QHBoxLayout()
        self.create_button = QPushButton("Criar")
        self.create_button.clicked.connect(self._handle_create)
        actions_layout.addWidget(self.create_button)

        self.update_button = QPushButton("Atualizar")
        self.update_button.clicked.connect(self._handle_update)
        actions_layout.addWidget(self.update_button)

        self.delete_button = QPushButton("Remover")
        self.delete_button.clicked.connect(self._handle_delete)
        actions_layout.addWidget(self.delete_button)

        actions_layout.addStretch(1)
        root_layout.addLayout(actions_layout)

        # Fechar
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        button_box.rejected.connect(self.reject)
        button_box.accepted.connect(self.accept)
        root_layout.addWidget(button_box)

    def refresh_table(self) -> None:
        """Atualiza a tabela aplicando os filtros de nome e tipo."""
        name_query = self.search_input.text().strip().lower()
        selected_type = self.type_filter.currentText()

        items = self._store.to_dict()
        filtered: list[tuple[str, str, Any]] = []
        for nome in sorted(items):
            entry = items[nome]
            tipo = entry["tipo"]
            valor = entry["valor"]
            if selected_type != _FILTER_ALL and tipo != selected_type:
                continue
            if name_query and name_query not in nome.lower():
                continue
            filtered.append((nome, tipo, valor))

        self.table.setRowCount(len(filtered))
        for row, (nome, tipo, valor) in enumerate(filtered):
            self.table.setItem(row, 0, QTableWidgetItem(nome))
            self.table.setItem(row, 1, QTableWidgetItem(tipo))
            self.table.setItem(row, 2, QTableWidgetItem(format_variable_value(valor)))

    def _on_selection_changed(self) -> None:
        row = self.table.currentRow()
        if row < 0:
            return
        name_item = self.table.item(row, 0)
        type_item = self.table.item(row, 1)
        value_item = self.table.item(row, 2)
        if name_item is not None:
            self.name_input.setText(name_item.text())
        if type_item is not None:
            self.type_combo.setCurrentText(type_item.text())
        if value_item is not None:
            self.value_input.setText(value_item.text())

    def _handle_create(self) -> None:
        nome = self.name_input.text().strip()
        tipo = self.type_combo.currentText()
        raw_value = self.value_input.text()

        if not nome:
            QMessageBox.warning(self, "Nome inválido", "Informe um nome para a variável.")
            return

        try:
            valor = parse_variable_value(tipo, raw_value)
            validate_value_type(tipo, valor)
            self._store.create(nome, tipo, valor)
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            QMessageBox.warning(self, "Erro ao criar variável", str(exc))
            return

        self.refresh_table()
        self.variables_changed.emit()

    def _handle_update(self) -> None:
        nome = self.name_input.text().strip()
        if not nome:
            QMessageBox.warning(self, "Nome inválido", "Selecione ou informe uma variável.")
            return

        try:
            tipo = self._store.get_type(nome)
            valor = parse_variable_value(tipo, self.value_input.text())
            validate_value_type(tipo, valor)
            self._store.set(nome, valor)
        except (KeyError, ValueError, TypeError, json.JSONDecodeError) as exc:
            QMessageBox.warning(self, "Erro ao atualizar variável", str(exc))
            return

        self.refresh_table()
        self.variables_changed.emit()

    def _handle_delete(self) -> None:
        nome = self.name_input.text().strip()
        if not nome:
            row = self.table.currentRow()
            if row >= 0 and self.table.item(row, 0) is not None:
                nome = self.table.item(row, 0).text()

        if not nome:
            QMessageBox.warning(self, "Seleção inválida", "Selecione uma variável para remover.")
            return

        try:
            self._store.delete(nome)
        except KeyError as exc:
            QMessageBox.warning(self, "Erro ao remover variável", str(exc))
            return

        self.name_input.clear()
        self.value_input.clear()
        self.refresh_table()
        self.variables_changed.emit()
