"""Painel seletor compacto com 7 ícones (5 camadas + Eventos + Colisão) e controles."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from PySide6.QtCore import QSignalBlocker, QSize, Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QSlider,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from core.map_data import DEFAULT_LAYER_SPECS
from editor.icons import create_icon


@dataclass
class LayerState:
    """Estado de edição e visualização de uma camada do mapa."""

    index: int
    name: str
    group: str
    visible: bool = True
    opacity: float = 1.0
    locked: bool = False


class LayerPanel(QWidget):
    """Barra horizontal de 7 ícones (5 camadas + Eventos + Colisão) e controles da camada."""

    layer_selected = Signal(int)
    events_mode_selected = Signal()
    collision_mode_selected = Signal()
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
        self._current_layer_index: int = self._layers[0].index if self._layers else 0
        self._active_mode: str = "layer"

        self.setStyleSheet(
            """
            QToolButton {
                background-color: #262B33;
                border: 1px solid #38404C;
                border-radius: 4px;
                padding: 3px;
            }
            QToolButton:hover {
                background-color: #323944;
                border: 1px solid #586375;
            }
            QToolButton:checked {
                background-color: #1F6FEB;
                border: 1px solid #58A6FF;
            }
            """
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        # Barra horizontal compacta com 7 ícones mutuamente exclusivos
        self.icon_bar_layout = QHBoxLayout()
        self.icon_bar_layout.setContentsMargins(0, 0, 0, 0)
        self.icon_bar_layout.setSpacing(3)

        self.mode_button_group = QButtonGroup(self)
        self.mode_button_group.setExclusive(True)

        self.layer_buttons: list[QToolButton] = []
        for idx, layer in enumerate(self._layers):
            btn = QToolButton(self)
            btn.setCheckable(True)
            btn.setIcon(create_icon(f"layer_{idx}", size=20))
            btn.setIconSize(QSize(20, 20))
            btn.setFixedSize(28, 28)
            btn.setToolTip(f"Camada {idx + 1}: {layer.name} ({layer.group})")
            btn.setObjectName(f"layer_btn_{idx}")
            btn.clicked.connect(lambda _checked=False, i=idx: self._on_layer_button_clicked(i))
            self.mode_button_group.addButton(btn)
            self.icon_bar_layout.addWidget(btn)
            self.layer_buttons.append(btn)

        self.events_button = QToolButton(self)
        self.events_button.setCheckable(True)
        self.events_button.setIcon(create_icon("events", size=20))
        self.events_button.setIconSize(QSize(20, 20))
        self.events_button.setFixedSize(28, 28)
        self.events_button.setToolTip("Camada de Eventos")
        self.events_button.setObjectName("events_layer_btn")
        self.events_button.clicked.connect(self._on_events_button_clicked)
        self.mode_button_group.addButton(self.events_button)
        self.icon_bar_layout.addWidget(self.events_button)

        self.collision_button = QToolButton(self)
        self.collision_button.setCheckable(True)
        self.collision_button.setIcon(create_icon("collision", size=20))
        self.collision_button.setIconSize(QSize(20, 20))
        self.collision_button.setFixedSize(28, 28)
        self.collision_button.setToolTip("Camada de Colisão")
        self.collision_button.setObjectName("collision_layer_btn")
        self.collision_button.clicked.connect(self._on_collision_button_clicked)
        self.mode_button_group.addButton(self.collision_button)
        self.icon_bar_layout.addWidget(self.collision_button)

        self.icon_bar_layout.addStretch()
        layout.addLayout(self.icon_bar_layout)

        self.icon_buttons: list[QToolButton] = [
            *self.layer_buttons,
            self.events_button,
            self.collision_button,
        ]

        # Controles compactos de visibilidade, trava e opacidade para as 5 camadas de tiles
        controls_row = QHBoxLayout()
        controls_row.setContentsMargins(0, 0, 0, 0)
        controls_row.setSpacing(6)

        self.visible_checkbox = QCheckBox("Visível")
        self.visible_checkbox.toggled.connect(self._on_visible_toggled)
        controls_row.addWidget(self.visible_checkbox)

        self.locked_checkbox = QCheckBox("Travada")
        self.locked_checkbox.toggled.connect(self._on_locked_toggled)
        controls_row.addWidget(self.locked_checkbox)

        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(0, 100)
        self.opacity_slider.setValue(100)
        self.opacity_slider.setToolTip("Opacidade da camada ativa")
        self.opacity_slider.valueChanged.connect(self._on_opacity_changed)
        controls_row.addWidget(self.opacity_slider, 1)

        self.opacity_label = QLabel("100%")
        controls_row.addWidget(self.opacity_label)
        layout.addLayout(controls_row)

        # Proxy oculto para compatibilidade com seleções programáticas legadas
        self.layer_list = QListWidget(self)
        self.layer_list.setVisible(False)
        for layer in self._layers:
            item = QListWidgetItem(f"{layer.name} [{layer.group}]")
            item.setData(Qt.ItemDataRole.UserRole, layer.index)
            self.layer_list.addItem(item)
        self.layer_list.currentRowChanged.connect(self._on_row_changed)

        if self._layers:
            self.set_active_layer(0, emit=False)

    @property
    def layers(self) -> list[LayerState]:
        """Retorna a lista de estados das camadas."""
        return self._layers

    @property
    def active_mode(self) -> str:
        """Retorna o modo ativo na barra de 7 ícones: 'layer', 'events' ou 'collision'."""
        return self._active_mode

    def current_layer_index(self) -> int:
        """Retorna o índice da camada de tiles atualmente selecionada."""
        return self._current_layer_index

    def get_layer(self, index: int) -> LayerState:
        """Retorna o estado da camada pelo índice."""
        for layer in self._layers:
            if layer.index == index:
                return layer
        raise IndexError(f"Camada inválida: {index}")

    def is_layer_locked(self, index: int) -> bool:
        """Indica se a camada informada está travada para edição."""
        return self.get_layer(index).locked

    def _set_tile_controls_enabled(self, enabled: bool) -> None:
        self.visible_checkbox.setEnabled(enabled)
        self.locked_checkbox.setEnabled(enabled)
        self.opacity_slider.setEnabled(enabled)

    def set_active_layer(self, layer_index: int, emit: bool = False) -> None:
        """Ativa visualmente uma das 5 camadas de tiles na barra de 7 ícones."""
        target_row = 0
        for row_idx, layer in enumerate(self._layers):
            if layer.index == layer_index:
                target_row = row_idx
                break
        if not self._layers:
            return
        layer = self._layers[target_row]
        self._current_layer_index = layer.index
        self._active_mode = "layer"
        with QSignalBlocker(self.mode_button_group):
            if 0 <= target_row < len(self.layer_buttons):
                self.layer_buttons[target_row].setChecked(True)
        with QSignalBlocker(self.layer_list):
            self.layer_list.setCurrentRow(target_row)
        self._set_tile_controls_enabled(True)
        self._sync_controls(layer)
        if emit:
            self.layer_selected.emit(layer.index)

    def set_events_mode_active(self, emit: bool = False) -> None:
        """Ativa visualmente o ícone da camada de Eventos."""
        self._active_mode = "events"
        with QSignalBlocker(self.mode_button_group):
            self.events_button.setChecked(True)
        self._set_tile_controls_enabled(False)
        if emit:
            self.events_mode_selected.emit()

    def set_collision_mode_active(self, emit: bool = False) -> None:
        """Ativa visualmente o ícone da camada de Colisão."""
        self._active_mode = "collision"
        with QSignalBlocker(self.mode_button_group):
            self.collision_button.setChecked(True)
        self._set_tile_controls_enabled(False)
        if emit:
            self.collision_mode_selected.emit()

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

        for idx, layer in enumerate(self._layers):
            if idx < len(self.layer_buttons):
                self.layer_buttons[idx].setToolTip(
                    f"Camada {idx + 1}: {layer.name} ({layer.group})"
                )

        with QSignalBlocker(self.layer_list):
            self.layer_list.clear()
            for layer in self._layers:
                item = QListWidgetItem(f"{layer.name} [{layer.group}]")
                item.setData(Qt.ItemDataRole.UserRole, layer.index)
                self.layer_list.addItem(item)
            self.layer_list.setCurrentRow(target_row)

        if self._layers:
            self._current_layer_index = self._layers[target_row].index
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

    def _on_layer_button_clicked(self, row: int) -> None:
        if 0 <= row < len(self._layers):
            layer = self._layers[row]
            self._current_layer_index = layer.index
            self._active_mode = "layer"
            with QSignalBlocker(self.layer_list):
                self.layer_list.setCurrentRow(row)
            self._set_tile_controls_enabled(True)
            self._sync_controls(layer)
            self.layer_selected.emit(layer.index)

    def _on_events_button_clicked(self) -> None:
        self._active_mode = "events"
        self._set_tile_controls_enabled(False)
        self.events_mode_selected.emit()

    def _on_collision_button_clicked(self) -> None:
        self._active_mode = "collision"
        self._set_tile_controls_enabled(False)
        self.collision_mode_selected.emit()

    def _on_row_changed(self, row: int) -> None:
        if 0 <= row < len(self._layers):
            layer = self._layers[row]
            self._current_layer_index = layer.index
            self._active_mode = "layer"
            with QSignalBlocker(self.mode_button_group):
                if 0 <= row < len(self.layer_buttons):
                    self.layer_buttons[row].setChecked(True)
            self._set_tile_controls_enabled(True)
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
