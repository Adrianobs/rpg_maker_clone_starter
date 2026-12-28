"""Painel seletor das 5 camadas do editor com visibilidade, opacidade e trava."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from PySide6.QtCore import QSignalBlocker, Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QSlider,
    QVBoxLayout,
    QWidget,
)


@dataclass
class LayerState:
    """Estado de edição e visualização de uma camada do mapa."""

    index: int
    name: str
    group: str
    visible: bool = True
    opacity: float = 1.0
    locked: bool = False


DEFAULT_LAYER_SPECS: tuple[tuple[str, str], ...] = (
    ("Chão", "abaixo_jogador"),
    ("Terreno", "abaixo_jogador"),
    ("Objetos Baixos", "mesma_altura"),
    ("Objetos Altos", "acima_jogador"),
    ("Telhados e Copa", "acima_jogador"),
)


class LayerPanel(QWidget):
    """Widget para seleção das 5 camadas e controle de visibilidade, opacidade e trava."""

    layer_selected = Signal(int)
    visibility_changed = Signal(int, bool)
    opacity_changed = Signal(int, float)
    lock_changed = Signal(int, bool)

    def __init__(
        self,
        layers: list[LayerState] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._layers: list[LayerState] = (
            list(layers)
            if layers is not None
            else [
                LayerState(index=i, name=name, group=group)
                for i, (name, group) in enumerate(DEFAULT_LAYER_SPECS)
            ]
        )

        self._updating_controls = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)

        title = QLabel("Camadas")
        layout.addWidget(title)

        self.layer_list = QListWidget()
        for layer in self._layers:
            item = QListWidgetItem(f"{layer.name} [{layer.group}]")
            item.setData(Qt.ItemDataRole.UserRole, layer.index)
            self.layer_list.addItem(item)
        self.layer_list.currentRowChanged.connect(self._on_row_changed)
        layout.addWidget(self.layer_list)

        toggles_row = QHBoxLayout()
        self.visible_checkbox = QCheckBox("Visível")
        self.visible_checkbox.toggled.connect(self._on_visible_toggled)
        toggles_row.addWidget(self.visible_checkbox)

        self.locked_checkbox = QCheckBox("Travada")
        self.locked_checkbox.toggled.connect(self._on_locked_toggled)
        toggles_row.addWidget(self.locked_checkbox)
        layout.addLayout(toggles_row)

        opacity_row = QHBoxLayout()
        opacity_row.addWidget(QLabel("Opacidade:"))
        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(0, 100)
        self.opacity_slider.setValue(100)
        self.opacity_slider.valueChanged.connect(self._on_opacity_changed)
        opacity_row.addWidget(self.opacity_slider)
        self.opacity_label = QLabel("100%")
        opacity_row.addWidget(self.opacity_label)
        layout.addLayout(opacity_row)

        if self._layers:
            self.layer_list.setCurrentRow(0)

    @property
    def layers(self) -> list[LayerState]:
        """Retorna a lista de estados das camadas."""
        return self._layers

    def current_layer_index(self) -> int:
        """Retorna o índice da camada atualmente selecionada."""
        row = self.layer_list.currentRow()
        if 0 <= row < len(self._layers):
            return self._layers[row].index
        return 0

    def get_layer(self, index: int) -> LayerState:
        """Retorna o estado da camada pelo índice."""
        for layer in self._layers:
            if layer.index == index:
                return layer
        raise IndexError(f"Camada inválida: {index}")

    def is_layer_locked(self, index: int) -> bool:
        """Indica se a camada informada está travada para edição."""
        return self.get_layer(index).locked

    def sync_from_map_data(self, map_data: dict[str, Any]) -> None:
        """Sincroniza nomes, profundidade, visibilidade, opacidade e trava a partir de `map_data`."""
        raw_layers = map_data.get("camadas", [])
        if not isinstance(raw_layers, list) or not raw_layers:
            return

        prev_index = self.current_layer_index()
        new_layers: list[LayerState] = []
        for idx, raw in enumerate(raw_layers):
            default_name, default_group = (
                DEFAULT_LAYER_SPECS[idx]
                if idx < len(DEFAULT_LAYER_SPECS)
                else (f"Camada {idx + 1}", "acima_jogador")
            )
            new_layers.append(
                LayerState(
                    index=int(raw.get("indice", idx)),
                    name=str(raw.get("nome", default_name)),
                    group=str(raw.get("posicao_vertical", default_group)),
                    visible=bool(raw.get("visivel", True)),
                    opacity=float(raw.get("opacidade", 1.0)),
                    locked=bool(raw.get("travada", False)),
                )
            )

        self._layers = new_layers
        target_row = 0
        for row_idx, layer in enumerate(self._layers):
            if layer.index == prev_index:
                target_row = row_idx
                break

        with QSignalBlocker(self.layer_list):
            self.layer_list.clear()
            for layer in self._layers:
                item = QListWidgetItem(f"{layer.name} [{layer.group}]")
                item.setData(Qt.ItemDataRole.UserRole, layer.index)
                self.layer_list.addItem(item)
            self.layer_list.setCurrentRow(target_row)

        if self._layers:
            self._sync_controls(self._layers[target_row])

    def _sync_controls(self, layer: LayerState) -> None:
        self._updating_controls = True
        try:
            self.visible_checkbox.setChecked(layer.visible)
            self.locked_checkbox.setChecked(layer.locked)
            percent = round(max(0.0, min(1.0, layer.opacity)) * 100)
            self.opacity_slider.setValue(percent)
            self.opacity_label.setText(f"{percent}%")
        finally:
            self._updating_controls = False

    def _on_row_changed(self, row: int) -> None:
        if 0 <= row < len(self._layers):
            layer = self._layers[row]
            self._sync_controls(layer)
            self.layer_selected.emit(layer.index)

    def _on_visible_toggled(self, checked: bool) -> None:
        if self._updating_controls:
            return
        layer = self.get_layer(self.current_layer_index())
        layer.visible = checked
        self.visibility_changed.emit(layer.index, checked)

    def _on_locked_toggled(self, checked: bool) -> None:
        if self._updating_controls:
            return
        layer = self.get_layer(self.current_layer_index())
        layer.locked = checked
        self.lock_changed.emit(layer.index, checked)

    def _on_opacity_changed(self, value: int) -> None:
        if self._updating_controls:
            return
        layer = self.get_layer(self.current_layer_index())
        opacity = value / 100.0
        layer.opacity = opacity
        self.opacity_label.setText(f"{value}%")
        self.opacity_changed.emit(layer.index, opacity)
