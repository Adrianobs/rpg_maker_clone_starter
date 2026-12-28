"""Diálogo de configuração de propriedades de um mapa (nome, dimensões, tileset e autotile)."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)


class MapConfigDialog(QDialog):
    """Diálogo para editar nome, largura, altura, imagem PNG de tileset e folha de autotile."""

    def __init__(
        self,
        nome: str,
        largura: int,
        altura: int,
        tileset_path: str | None = None,
        autotile_path: str | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Configurar Mapa")
        self.setMinimumWidth(420)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.name_edit = QLineEdit(nome, self)
        form.addRow("Nome:", self.name_edit)

        self.width_spin = QSpinBox(self)
        self.width_spin.setRange(1, 1000)
        self.width_spin.setValue(max(1, int(largura)))
        form.addRow("Largura:", self.width_spin)

        self.height_spin = QSpinBox(self)
        self.height_spin.setRange(1, 1000)
        self.height_spin.setValue(max(1, int(altura)))
        form.addRow("Altura:", self.height_spin)

        tileset_row = QHBoxLayout()
        self.tileset_path_edit = QLineEdit(tileset_path or "", self)
        self.tileset_browse_btn = QPushButton("Procurar...", self)
        self.tileset_browse_btn.clicked.connect(self._browse_tileset)
        tileset_row.addWidget(self.tileset_path_edit)
        tileset_row.addWidget(self.tileset_browse_btn)
        form.addRow("Tileset PNG:", tileset_row)

        autotile_row = QHBoxLayout()
        self.autotile_path_edit = QLineEdit(autotile_path or "", self)
        self.autotile_browse_btn = QPushButton("Procurar...", self)
        self.autotile_browse_btn.clicked.connect(self._browse_autotile)
        autotile_row.addWidget(self.autotile_path_edit)
        autotile_row.addWidget(self.autotile_browse_btn)
        form.addRow("Autotile PNG (opcional):", autotile_row)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            parent=self,
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _browse_tileset(self) -> None:
        selected, _ = QFileDialog.getOpenFileName(
            self,
            "Selecionar Tileset PNG",
            str(Path("assets") / "tilesets"),
            "Imagens PNG (*.png)",
        )
        if selected:
            self.tileset_path_edit.setText(selected)

    def _browse_autotile(self) -> None:
        selected, _ = QFileDialog.getOpenFileName(
            self,
            "Selecionar Autotile PNG",
            str(Path("assets") / "tilesets"),
            "Imagens PNG (*.png)",
        )
        if selected:
            self.autotile_path_edit.setText(selected)

    def selected_name(self) -> str:
        """Retorna o nome informado (com fallback não vazio)."""
        return self.name_edit.text().strip()

    def selected_width(self) -> int:
        """Retorna a largura selecionada."""
        return int(self.width_spin.value())

    def selected_height(self) -> int:
        """Retorna a altura selecionada."""
        return int(self.height_spin.value())

    def selected_tileset_path(self) -> str | None:
        """Retorna o caminho do tileset PNG ou None se vazio."""
        text = self.tileset_path_edit.text().strip()
        return text or None

    def selected_autotile_path(self) -> str | None:
        """Retorna o caminho da folha de autotile PNG ou None se vazio."""
        text = self.autotile_path_edit.text().strip()
        return text or None
