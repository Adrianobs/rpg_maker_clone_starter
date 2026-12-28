"""Janela principal do editor em PySide6 otimizada para monitores wide e ultrawide."""

from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from PySide6.QtCore import QEvent, QObject, QPoint, QSignalBlocker, Qt
from PySide6.QtGui import QAction, QKeyEvent, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QApplication,
    QDialog,
    QFileDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QScrollArea,
    QSplitter,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from core.autotile import get_terrain_index, is_autotile_id, make_autotile_id
from core.map_data import DEFAULT_TILE_SIZE, create_map, resize_map, save_map
from core.project_data import (
    add_map_node,
    create_project,
    remove_map_node,
    update_map_node,
)
from core.tileset import (
    DEFAULT_TILESET_ID,
    resolve_map_autotile_path,
    resolve_map_tileset_path,
)
from core.variables import VariableStore
from editor.collapsible_section import CollapsibleSection
from editor.collision_palette import CollisionPalette
from editor.event_inspector import EventInspector
from editor.icons import create_icon
from editor.layer_panel import LayerPanel
from editor.map_canvas import MapCanvas
from editor.map_config_dialog import MapConfigDialog
from editor.map_tree_panel import MapTreePanel
from editor.minimap import MinimapWidget
from editor.tileset_palette import AutotilePalette, TilesetPalette
from editor.variables_dialog import VariablesDialog

TOOL_LABELS: tuple[tuple[str, str], ...] = (
    ("pencil", "Lápis"),
    ("eraser", "Borracha"),
    ("bucket", "Balde"),
    ("rectangle", "Retângulo"),
    ("circle", "Círculo"),
    ("triangle", "Triângulo"),
    ("polygon", "Polígono"),
    ("select", "Seleção"),
)

# Alias de compatibilidade consolidado em MapConfigDialog
ResizeMapDialog = MapConfigDialog


class EditorMainWindow(QMainWindow):
    """Janela principal com divisores redimensionáveis para paleta, canvas, camadas e inspetor."""

    def __init__(
        self,
        map_data: dict[str, Any] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("RPG Maker Clone - Editor")
        self.resize(1600, 900)

        self.variable_store = VariableStore()
        self.event_clipboard: dict[str, Any] | None = None
        self.layer_panel = LayerPanel()
        self.canvas = MapCanvas(
            map_data=map_data,
            is_layer_locked=self.layer_panel.is_layer_locked,
            is_layer_visible=lambda idx: self.layer_panel.get_layer(idx).visible,
            get_layer_opacity=lambda idx: self.layer_panel.get_layer(idx).opacity,
        )
        self.layer_panel.sync_from_map_data(self.canvas.map_data)

        self.layer_panel.layer_selected.connect(self.canvas.set_active_layer)
        self.layer_panel.events_mode_selected.connect(self._on_layer_panel_events_selected)
        self.layer_panel.collision_mode_selected.connect(self._on_layer_panel_collision_selected)
        self.layer_panel.visibility_changed.connect(self._on_layer_visibility_changed)
        self.layer_panel.opacity_changed.connect(self._on_layer_opacity_changed)
        self.layer_panel.lock_changed.connect(self._on_layer_lock_changed)

        # Paleta de tileset e autotile (barra lateral esquerda)
        self.palette_panel = QWidget()
        palette_layout = QVBoxLayout(self.palette_panel)
        palette_layout.setContentsMargins(6, 6, 6, 6)
        tileset_path = self._resolve_tileset_path_for_map(self.canvas.map_data)
        autotile_path = self._resolve_autotile_path_for_map(self.canvas.map_data)
        self.tileset_palette = TilesetPalette(
            tile_size=self.canvas.tile_size,
            tileset_path=tileset_path,
            parent=self.palette_panel,
        )
        self.tileset_palette.tile_selected.connect(self.canvas.set_active_tile_id)
        self.autotile_palette = AutotilePalette(
            tile_size=self.canvas.tile_size,
            autotile_path=autotile_path,
            parent=self.palette_panel,
        )
        self.autotile_palette.tile_selected.connect(self.canvas.set_active_tile_id)
        self.canvas.tile_picked.connect(self._on_canvas_tile_picked)
        self.canvas.set_tileset_path(tileset_path)
        self.canvas.set_autotile_path(autotile_path)
        self._applied_tileset_key: tuple[object, ...] | None = self._tileset_key_for_map(
            self.canvas.map_data
        )
        self.canvas.set_active_tile_id(self.tileset_palette.selected_tile_id)
        self.collision_palette = CollisionPalette(parent=self.palette_panel)
        self.collision_palette.collision_code_selected.connect(
            self.canvas.set_active_collision_code
        )
        palette_layout.addWidget(self.tileset_palette)
        palette_layout.addWidget(self.autotile_palette)
        palette_layout.addWidget(self.collision_palette)
        self._sync_palette_visibility()
        self.palette_panel.setMinimumWidth(180)

        # Árvore de Mapas (barra lateral esquerda)
        initial_map = self.canvas.map_data
        initial_id = str(initial_map.get("id") or "mapa_001")
        initial_name = str(initial_map.get("nome") or "Mapa Inicial")
        initial_map["id"] = initial_id
        initial_map["nome"] = initial_name
        self.active_map_id: str = initial_id
        self.maps: dict[str, dict[str, Any]] = {initial_id: initial_map}
        self._map_counter = 1
        self.project_data: dict[str, Any] = create_project(
            nome="Projeto RPG",
            mapa_inicial=initial_id,
            tamanho_tile_padrao=int(initial_map.get("tamanho_tile", DEFAULT_TILE_SIZE)),
            mapas=[
                {
                    "id": initial_id,
                    "nome": initial_name,
                    "parent_id": initial_map.get("parent_id"),
                    "arquivo": f"maps/{initial_id}.json",
                }
            ],
        )

        self.map_tree_panel = MapTreePanel()
        self.map_tree_panel.populate(
            self.project_data.get("mapas", []),
            active_map_id=self.active_map_id,
        )
        self.map_tree_panel.map_selected.connect(self.switch_active_map)
        self.map_tree_panel.new_map_requested.connect(
            lambda: self.create_new_map(parent_id=None)
        )
        self.map_tree_panel.new_submap_requested.connect(
            lambda parent_id: self.create_new_map(parent_id=parent_id)
        )
        self.map_tree_panel.configure_map_requested.connect(self.open_map_config_dialog)
        self.map_tree_panel.delete_map_requested.connect(self.delete_map)

        # Minimapa
        self.minimap = MinimapWidget(
            map_data=self.canvas.map_data,
            is_layer_visible=lambda idx: self.layer_panel.get_layer(idx).visible,
            tileset_cache=self.canvas.tileset_cache,
        )
        self.canvas.viewport_changed.connect(self.minimap.set_viewport_rect)
        self.canvas.map_changed.connect(self._on_canvas_map_changed)
        self.minimap.set_viewport_rect(self.canvas.get_viewport_rect())

        # Inspetor de propriedades e eventos (oculto contextualmente sem evento selecionado)
        self.inspector_panel = QWidget()
        inspector_layout = QVBoxLayout(self.inspector_panel)
        inspector_layout.setContentsMargins(6, 6, 6, 6)
        self.inspector_status = QLabel("Ferramenta: pencil | Camada: 0")
        inspector_layout.addWidget(self.inspector_status)
        self.event_inspector = EventInspector()
        self.event_inspector.set_map_bounds(
            int(self.canvas.map_data.get("largura", 1)),
            int(self.canvas.map_data.get("altura", 1)),
        )
        has_selected_event = self.canvas.selected_event_cell is not None
        self.event_inspector.setEnabled(has_selected_event)
        self.event_inspector.setVisible(has_selected_event)
        self.event_inspector.event_changed.connect(self.canvas.update_event)
        inspector_layout.addWidget(self.event_inspector)
        inspector_layout.addStretch()

        # Seções colapsáveis na barra lateral esquerda única
        self.palette_section = CollapsibleSection("Paleta de Tileset", self.palette_panel)
        self.map_tree_section = CollapsibleSection(
            "Árvore de Mapas", self.map_tree_panel
        )
        self.layers_section = CollapsibleSection("Camadas", self.layer_panel)
        self.minimap_section = CollapsibleSection("Minimapa", self.minimap)
        self.inspector_section = CollapsibleSection("Inspetor", self.inspector_panel)

        self.left_splitter = QSplitter(Qt.Orientation.Vertical)
        self.left_splitter.addWidget(self.layers_section)
        self.left_splitter.addWidget(self.palette_section)
        self.left_splitter.addWidget(self.map_tree_section)
        self.left_splitter.addWidget(self.minimap_section)
        self.left_splitter.addWidget(self.inspector_section)
        self.left_splitter.setChildrenCollapsible(True)
        self.left_splitter.setMinimumWidth(260)
        self.left_splitter.setSizes([95, 320, 120, 160, 0])
        self._set_event_inspector_visible(has_selected_event)

        # Canvas central dentro de área rolável
        self.canvas_scroll = QScrollArea()
        self.canvas_scroll.setWidgetResizable(False)
        self.canvas_scroll.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.canvas_scroll.setWidget(self.canvas)
        self.canvas_scroll.setMinimumWidth(360)
        self.canvas_scroll.horizontalScrollBar().valueChanged.connect(
            lambda _val: self.canvas.emit_viewport_changed()
        )
        self.canvas_scroll.verticalScrollBar().valueChanged.connect(
            lambda _val: self.canvas.emit_viewport_changed()
        )

        self.canvas.tool_changed.connect(self._update_inspector)
        self.canvas.event_mode_changed.connect(self._on_event_mode_changed)
        self.canvas.collision_mode_changed.connect(self._on_collision_mode_changed)
        self.canvas.autotile_changed.connect(self._on_autotile_mode_changed)
        self.canvas.event_selected.connect(self._on_canvas_event_selected)
        self.canvas.event_selection_cleared.connect(self._on_canvas_event_selection_cleared)
        self.canvas.event_context_menu_requested.connect(self._open_event_context_menu)
        self.layer_panel.layer_selected.connect(self._on_layer_selected)

        # Divisor horizontal único: barra lateral esquerda + canvas central (sem barra direita)
        self.main_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.main_splitter.addWidget(self.left_splitter)
        self.main_splitter.addWidget(self.canvas_scroll)
        self.main_splitter.setChildrenCollapsible(False)
        self.main_splitter.setSizes([320, 1280])
        self.setCentralWidget(self.main_splitter)

        self._build_toolbar()
        self._build_shortcuts()
        self._install_space_pan_filters()

    def _install_space_pan_filters(self) -> None:
        for widget in (
            self.layer_panel,
            self.layer_panel.layer_list,
            *self.layer_panel.icon_buttons,
            self.map_tree_panel.tree,
            self.tileset_palette,
            self.tileset_palette.grid,
            self.autotile_palette,
            self.autotile_palette.grid,
            self.canvas_scroll,
        ):
            widget.installEventFilter(self)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """Encaminha a tecla Espaço para pan no canvas quando painéis auxiliares têm foco."""
        if event.type() in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
            key_event = event  # type: ignore[assignment]
            if (
                isinstance(key_event, QKeyEvent)
                and key_event.key() == Qt.Key.Key_Space
                and not self._is_text_input_focused()
            ):
                if not key_event.isAutoRepeat():
                    self.canvas.set_space_held(event.type() == QEvent.Type.KeyPress)
                return True
        return super().eventFilter(watched, event)

    @staticmethod
    def _is_text_input_focused() -> bool:
        focus = QApplication.focusWidget()
        return isinstance(focus, (QLineEdit, QAbstractSpinBox))

    def _build_toolbar(self) -> None:
        toolbar = QToolBar("Ferramentas", self)
        toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        toolbar.setStyleSheet(
            """
            QToolBar {
                background-color: #1E2228;
                border-bottom: 1px solid #30363D;
                spacing: 4px;
                padding: 2px 4px;
            }
            QToolButton {
                color: #D0D7DE;
                background-color: transparent;
                border: 1px solid transparent;
                border-radius: 4px;
                padding: 4px;
            }
            QToolButton:hover {
                background-color: #30363D;
                border: 1px solid #484F58;
            }
            QToolButton:checked {
                background-color: #1F6FEB;
                border: 1px solid #58A6FF;
                color: #FFFFFF;
            }
            """
        )
        self.main_toolbar = toolbar
        self.addToolBar(toolbar)

        self.tool_actions: dict[str, QAction] = {}
        for tool_id, label in TOOL_LABELS:
            action = QAction(create_icon(tool_id), "", self)
            action.setToolTip(f"Ferramenta: {label}")
            action.setCheckable(True)
            action.setChecked(tool_id == self.canvas.tool)
            action.triggered.connect(lambda _checked=False, tid=tool_id: self.select_tool(tid))
            toolbar.addAction(action)
            self.tool_actions[tool_id] = action

        toolbar.addSeparator()

        self.copy_region_action = QAction("Copiar Região", self)
        self.copy_region_action.setToolTip("Copiar região selecionada (Ctrl+C)")
        self.copy_region_action.triggered.connect(lambda _checked=False: self.canvas.copy_selection())
        toolbar.addAction(self.copy_region_action)

        self.paste_region_action = QAction("Colar Região", self)
        self.paste_region_action.setToolTip("Colar região copiada (Ctrl+V)")
        self.paste_region_action.triggered.connect(
            lambda _checked=False: self.canvas.paste_selection()
        )
        toolbar.addAction(self.paste_region_action)

        toolbar.addSeparator()

        self.undo_action = QAction(create_icon("undo"), "", self)
        self.undo_action.setToolTip("Desfazer última ação (Ctrl+Z)")
        self.undo_action.triggered.connect(self.canvas.undo)
        toolbar.addAction(self.undo_action)

        self.redo_action = QAction(create_icon("redo"), "", self)
        self.redo_action.setToolTip("Refazer ação desfeita (Ctrl+Y)")
        self.redo_action.triggered.connect(self.canvas.redo)
        toolbar.addAction(self.redo_action)

        toolbar.addSeparator()

        self.grid_action = QAction("Grade", self)
        self.grid_action.setCheckable(True)
        self.grid_action.setChecked(self.canvas.show_grid)
        self.grid_action.toggled.connect(self.canvas.set_show_grid)
        self.canvas.grid_visibility_changed.connect(self.grid_action.setChecked)
        toolbar.addAction(self.grid_action)

        self.autotile_action = QAction("Autotile", self)
        self.autotile_action.setCheckable(True)
        self.autotile_action.setChecked(self.canvas.autotile_enabled)
        self.autotile_action.toggled.connect(self.canvas.set_autotile_enabled)
        toolbar.addAction(self.autotile_action)

        toolbar.addSeparator()

        self.event_mode_action = QAction("Modo Eventos", self)
        self.event_mode_action.setCheckable(True)
        self.event_mode_action.setChecked(self.canvas.event_mode)
        self.event_mode_action.toggled.connect(self.canvas.set_event_mode)
        toolbar.addAction(self.event_mode_action)

        self.collision_mode_action = QAction("Editar Colisão", self)
        self.collision_mode_action.setCheckable(True)
        self.collision_mode_action.setChecked(self.canvas.collision_mode)
        self.collision_mode_action.toggled.connect(self.canvas.set_collision_mode)
        toolbar.addAction(self.collision_mode_action)

        self.variables_action = QAction("Variáveis", self)
        self.variables_action.triggered.connect(self.open_variables_dialog)
        toolbar.addAction(self.variables_action)

        self.load_tileset_action = QAction("Carregar Tileset", self)
        self.load_tileset_action.triggered.connect(
            lambda _checked=False: self.open_load_tileset_dialog()
        )
        toolbar.addAction(self.load_tileset_action)

        self.configure_map_action = QAction("Configurar Mapa", self)
        self.configure_map_action.triggered.connect(
            lambda _checked=False: self.open_map_config_dialog()
        )
        toolbar.addAction(self.configure_map_action)
        self.resize_map_action = self.configure_map_action

        toolbar.addSeparator()

        self.quick_test_action = QAction("Teste Rápido", self)
        self.quick_test_action.triggered.connect(lambda _checked=False: self.launch_quick_test())
        toolbar.addAction(self.quick_test_action)

    def _build_shortcuts(self) -> None:
        """Registra os atalhos globais de teclado do editor."""
        self.shortcuts = [
            QShortcut(QKeySequence("G"), self, activated=self._shortcut_toggle_grid),
            QShortcut(
                QKeySequence("B"),
                self,
                activated=lambda: self._shortcut_select_tool("pencil"),
            ),
            QShortcut(
                QKeySequence("E"),
                self,
                activated=lambda: self._shortcut_select_tool("eraser"),
            ),
            QShortcut(
                QKeySequence("F"),
                self,
                activated=lambda: self._shortcut_select_tool("bucket"),
            ),
            QShortcut(QKeySequence("Ctrl+Z"), self, activated=self._shortcut_undo),
            QShortcut(QKeySequence("Ctrl+Y"), self, activated=self._shortcut_redo),
            QShortcut(QKeySequence("Ctrl+C"), self, activated=self._shortcut_copy),
            QShortcut(QKeySequence("Ctrl+V"), self, activated=self._shortcut_paste),
        ]

    def _shortcut_toggle_grid(self) -> None:
        if not self._is_text_input_focused():
            self.canvas.toggle_grid()

    def _shortcut_select_tool(self, tool_id: str) -> None:
        if not self._is_text_input_focused():
            self.select_tool(tool_id)

    def _shortcut_undo(self) -> None:
        if not self._is_text_input_focused():
            self.canvas.undo()

    def _shortcut_redo(self) -> None:
        if not self._is_text_input_focused():
            self.canvas.redo()

    def _shortcut_copy(self) -> None:
        if not self._is_text_input_focused():
            self.canvas.copy_selection()

    def _shortcut_paste(self) -> None:
        if not self._is_text_input_focused():
            self.canvas.paste_selection()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        """Trata atalhos diretos de teclado quando não consumidos por QShortcut."""
        if not self._is_text_input_focused():
            mods = event.modifiers()
            ctrl = bool(mods & Qt.KeyboardModifier.ControlModifier)
            no_mod = mods == Qt.KeyboardModifier.NoModifier
            key = event.key()

            if (
                no_mod
                and key == Qt.Key.Key_Delete
                and self.canvas.event_mode
                and self.canvas.selected_event_cell is not None
            ):
                self.canvas.delete_selected_event()
                event.accept()
                return
            if no_mod and key == Qt.Key.Key_Space and not event.isAutoRepeat():
                self.canvas.set_space_held(True)
                event.accept()
                return
            if no_mod and key == Qt.Key.Key_G:
                self.canvas.toggle_grid()
                event.accept()
                return
            if no_mod and key == Qt.Key.Key_B:
                self.select_tool("pencil")
                event.accept()
                return
            if no_mod and key == Qt.Key.Key_E:
                self.select_tool("eraser")
                event.accept()
                return
            if no_mod and key == Qt.Key.Key_F:
                self.select_tool("bucket")
                event.accept()
                return
            if ctrl and key == Qt.Key.Key_Z:
                self.canvas.undo()
                event.accept()
                return
            if ctrl and key == Qt.Key.Key_Y:
                self.canvas.redo()
                event.accept()
                return
            if ctrl and key == Qt.Key.Key_C:
                self.canvas.copy_selection()
                event.accept()
                return
            if ctrl and key == Qt.Key.Key_V:
                self.canvas.paste_selection()
                event.accept()
                return
        super().keyPressEvent(event)

    def keyReleaseEvent(self, event: QKeyEvent) -> None:
        """Libera o estado de Espaço para pan."""
        if event.key() == Qt.Key.Key_Space and not event.isAutoRepeat():
            self.canvas.set_space_held(False)
        super().keyReleaseEvent(event)

    def _on_layer_visibility_changed(self, layer_index: int, visible: bool) -> None:
        layers = self.canvas.map_data.get("camadas", [])
        if 0 <= layer_index < len(layers):
            layers[layer_index]["visivel"] = bool(visible)
        self.canvas.update()
        self.minimap.update()

    def _on_layer_opacity_changed(self, layer_index: int, opacity: float) -> None:
        layers = self.canvas.map_data.get("camadas", [])
        if 0 <= layer_index < len(layers):
            layers[layer_index]["opacidade"] = float(opacity)
        self.canvas.update()
        self.minimap.update()

    def _on_layer_lock_changed(self, layer_index: int, locked: bool) -> None:
        layers = self.canvas.map_data.get("camadas", [])
        if 0 <= layer_index < len(layers):
            layers[layer_index]["travada"] = bool(locked)
        self.canvas.update()

    def _on_layer_selected(self, layer_index: int) -> None:
        if self.canvas.event_mode:
            self.canvas.set_event_mode(False)
        if self.canvas.collision_mode:
            self.canvas.set_collision_mode(False)
        self.canvas.selected_event_cell = None
        self._on_canvas_event_selection_cleared()
        self.layer_panel.set_active_layer(layer_index, emit=False)
        self._update_inspector()

    def _on_layer_panel_events_selected(self) -> None:
        if self.canvas.collision_mode:
            self.canvas.set_collision_mode(False)
        self.canvas.set_event_mode(True)
        self.layer_panel.set_events_mode_active(emit=False)
        self._update_inspector()

    def _on_layer_panel_collision_selected(self) -> None:
        if self.canvas.event_mode:
            self.canvas.set_event_mode(False)
        self.canvas.selected_event_cell = None
        self._on_canvas_event_selection_cleared()
        self.canvas.set_collision_mode(True)
        self.layer_panel.set_collision_mode_active(emit=False)
        self._update_inspector()

    def _on_canvas_map_changed(self) -> None:
        if hasattr(self, "maps") and hasattr(self, "active_map_id"):
            self.maps[self.active_map_id] = self.canvas.map_data
        self.layer_panel.sync_from_map_data(self.canvas.map_data)
        self.minimap.set_map_data(self.canvas.map_data)
        self.minimap.set_viewport_rect(self.canvas.get_viewport_rect())
        self.event_inspector.set_map_bounds(
            int(self.canvas.map_data.get("largura", 1)),
            int(self.canvas.map_data.get("altura", 1)),
        )
        has_event = self.canvas.selected_event_cell is not None
        self._set_event_inspector_visible(has_event)
        current_key = self._tileset_key_for_map(self.canvas.map_data)
        if current_key != getattr(self, "_applied_tileset_key", None):
            self._apply_tileset_for_map(self.canvas.map_data)

    def _set_event_inspector_visible(self, visible: bool) -> None:
        self.event_inspector.setEnabled(visible)
        self.event_inspector.setVisible(visible)
        if hasattr(self, "inspector_section"):
            self.inspector_section.setVisible(visible)
            if visible:
                self.inspector_section.set_collapsed(False)
                sizes = self.left_splitter.sizes()
                idx = self.left_splitter.indexOf(self.inspector_section)
                if 0 <= idx < len(sizes) and sizes[idx] <= 0:
                    sizes[idx] = 260
                    self.left_splitter.setSizes(sizes)

    def _on_canvas_event_selected(self, event_data: dict[str, Any]) -> None:
        self._set_event_inspector_visible(True)
        self.event_inspector.load_event(event_data)
        self.event_inspector.updateGeometry()
        QApplication.processEvents()

    def _on_canvas_event_selection_cleared(self) -> None:
        self._set_event_inspector_visible(False)

    def edit_event_at(self, gx: int, gy: int) -> bool:
        """Seleciona o evento existente na célula e foca o EventInspector."""
        cell = (gx, gy)
        if cell not in self.canvas.events:
            return False
        self.canvas.selected_event_cell = cell
        self._on_canvas_event_selected(copy.deepcopy(self.canvas.events[cell]))
        self.event_inspector.id_input.setFocus()
        self.canvas.update()
        return True

    def copy_event_at(self, gx: int, gy: int) -> bool:
        """Armazena uma cópia profunda do evento no clipboard interno do editor."""
        event_data = self.canvas.events.get((gx, gy))
        if event_data is None:
            return False
        self.event_clipboard = copy.deepcopy(event_data)
        return True

    def paste_event_at(self, gx: int, gy: int) -> dict[str, Any] | None:
        """Cola o evento do clipboard interno na célula indicada com ID único."""
        if self.event_clipboard is None:
            return None
        return self.canvas.paste_event_at(gx, gy, self.event_clipboard)

    def duplicate_event_at(self, gx: int, gy: int) -> dict[str, Any] | None:
        """Duplica o evento na célula indicada para a primeira célula livre adjacente."""
        return self.canvas.duplicate_event_at(gx, gy)

    def delete_event_at(self, gx: int, gy: int) -> bool:
        """Remove o evento na célula indicada."""
        return self.canvas.delete_event_at(gx, gy)

    def build_event_context_menu(self, gx: int, gy: int) -> QMenu:
        """Constrói o menu de contexto para evento existente ou célula vazia."""
        menu = QMenu(self)
        if (gx, gy) in self.canvas.events:
            edit_action = menu.addAction("Editar")
            edit_action.triggered.connect(lambda _checked=False: self.edit_event_at(gx, gy))
            copy_action = menu.addAction("Copiar")
            copy_action.triggered.connect(lambda _checked=False: self.copy_event_at(gx, gy))
            duplicate_action = menu.addAction("Duplicar")
            duplicate_action.triggered.connect(
                lambda _checked=False: self.duplicate_event_at(gx, gy)
            )
            delete_action = menu.addAction("Deletar")
            delete_action.triggered.connect(lambda _checked=False: self.delete_event_at(gx, gy))
        else:
            new_action = menu.addAction("Novo Evento")
            new_action.triggered.connect(
                lambda _checked=False: self.canvas.create_event_at(gx, gy)
            )
            paste_action = menu.addAction("Colar")
            paste_action.setEnabled(self.event_clipboard is not None)
            paste_action.triggered.connect(lambda _checked=False: self.paste_event_at(gx, gy))
        return menu

    def _open_event_context_menu(self, gx: int, gy: int, global_pos: QPoint) -> None:
        menu = self.build_event_context_menu(gx, gy)
        menu.exec(global_pos)

    def _on_event_mode_changed(self, enabled: bool) -> None:
        if hasattr(self, "event_mode_action"):
            with QSignalBlocker(self.event_mode_action):
                self.event_mode_action.setChecked(enabled)
        if enabled:
            self.layer_panel.set_events_mode_active(emit=False)
        else:
            self.canvas.selected_event_cell = None
            self._on_canvas_event_selection_cleared()
            if not self.canvas.collision_mode:
                self.layer_panel.set_active_layer(self.canvas.active_layer, emit=False)
        self._update_inspector()

    @staticmethod
    def _resolve_tileset_path_for_map(map_data: dict[str, Any]) -> Path:
        return resolve_map_tileset_path(map_data)

    @staticmethod
    def _resolve_autotile_path_for_map(map_data: dict[str, Any]) -> Path:
        return resolve_map_autotile_path(map_data)

    def _tileset_key_for_map(self, map_data: dict[str, Any]) -> tuple[object, ...]:
        return (
            map_data.get("tileset_id"),
            map_data.get("tileset_path"),
            map_data.get("autotile_id"),
            map_data.get("autotile_path"),
            int(map_data.get("tamanho_tile", self.canvas.tile_size)),
        )

    def _flush_event_inspector_if_active(self) -> None:
        if self.canvas.selected_event_cell is not None and self.event_inspector.isEnabled():
            self.event_inspector.flush_pending_edits()

    def _sync_palette_visibility(self) -> None:
        show_collision = self.canvas.collision_mode
        show_autotile = (not show_collision) and self.canvas.autotile_enabled
        show_tileset = (not show_collision) and (not self.canvas.autotile_enabled)
        self.collision_palette.setVisible(show_collision)
        self.autotile_palette.setVisible(show_autotile)
        self.tileset_palette.setVisible(show_tileset)

    def _on_canvas_tile_picked(self, tile_id: int) -> None:
        if is_autotile_id(tile_id):
            self.autotile_palette.select_tile(tile_id)
        else:
            self.tileset_palette.select_tile(tile_id)

    def _on_autotile_mode_changed(self, enabled: bool) -> None:
        if hasattr(self, "autotile_action"):
            with QSignalBlocker(self.autotile_action):
                self.autotile_action.setChecked(enabled)
        if hasattr(self, "autotile_palette") and hasattr(self, "tileset_palette"):
            self._sync_palette_visibility()
            if enabled:
                if (
                    not is_autotile_id(self.canvas.active_tile_id)
                    and not self.autotile_palette.is_fallback
                ):
                    self.canvas.set_active_tile_id(self.autotile_palette.selected_tile_id)
            elif is_autotile_id(self.canvas.active_tile_id):
                self.canvas.set_active_tile_id(self.tileset_palette.selected_tile_id)
        self._update_inspector()

    def _on_collision_mode_changed(self, enabled: bool) -> None:
        if hasattr(self, "collision_mode_action"):
            with QSignalBlocker(self.collision_mode_action):
                self.collision_mode_action.setChecked(enabled)
        if enabled:
            self.canvas.selected_event_cell = None
            self._on_canvas_event_selection_cleared()
            self.layer_panel.set_collision_mode_active(emit=False)
        elif not self.canvas.event_mode:
            self.layer_panel.set_active_layer(self.canvas.active_layer, emit=False)
        if hasattr(self, "tileset_palette") and hasattr(self, "collision_palette"):
            self._sync_palette_visibility()
            if not enabled:
                self._apply_tileset_for_map(self.canvas.map_data)
        self._update_inspector()

    def load_tileset_file(self, tileset_path: Path | str) -> bool:
        """Carrega um arquivo PNG de tileset sincronizando mapa, paleta, canvas e minimapa."""
        path = Path(tileset_path)
        self.canvas.map_data["tileset_path"] = str(path)
        self.canvas.map_data["tileset_id"] = (
            str(path) if path.is_absolute() else path.stem
        )
        loaded_palette = self.tileset_palette.load_tileset(path, tile_size=self.canvas.tile_size)
        loaded_canvas = self.canvas.set_tileset_path(path)
        self._applied_tileset_key = self._tileset_key_for_map(self.canvas.map_data)
        self.canvas.set_active_tile_id(self.tileset_palette.selected_tile_id)
        self.minimap.update()
        return loaded_palette and loaded_canvas

    def open_load_tileset_dialog(self) -> Path | None:
        """Abre diálogo de seleção de PNG para carregar novo tileset no editor."""
        selected_file, _ = QFileDialog.getOpenFileName(
            self,
            "Carregar Tileset PNG",
            str(Path("assets") / "tilesets"),
            "Imagens PNG (*.png)",
        )
        if not selected_file:
            return None
        path = Path(selected_file)
        self.load_tileset_file(path)
        return path

    def launch_quick_test(
        self,
        output_dir: Path | None = None,
    ) -> tuple[subprocess.Popen[bytes], Path, Path]:
        """Salva o mapa e as variáveis atuais em JSON UTF-8 e inicia o runtime isolado."""
        self._flush_event_inspector_if_active()

        target_dir = (
            Path(output_dir)
            if output_dir is not None
            else Path(tempfile.mkdtemp(prefix="rpg_quick_test_"))
        )
        target_dir.mkdir(parents=True, exist_ok=True)

        map_path = target_dir / "map.json"
        variables_path = target_dir / "variables.json"

        if (
            "id" in self.canvas.map_data
            and "nome" in self.canvas.map_data
            and len(self.canvas.map_data.get("camadas", [])) == 5
        ):
            save_map(self.canvas.map_data, map_path)
        else:
            map_path.write_text(
                json.dumps(self.canvas.map_data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        self.variable_store.save(variables_path)

        process = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "runtime",
                "--map",
                str(map_path),
                "--variables",
                str(variables_path),
            ]
        )
        return process, map_path, variables_path

    def open_variables_dialog(self) -> VariablesDialog:
        """Abre o diálogo global de gerenciamento de variáveis tipadas."""
        dialog = VariablesDialog(store=self.variable_store, parent=self)
        dialog.exec()
        return dialog

    def resize_active_map(self, nova_largura: int, nova_altura: int) -> dict[str, Any]:
        """Redimensiona o mapa ativo via core/map_data.py e sincroniza toda a interface."""
        self._flush_event_inspector_if_active()
        resized = resize_map(self.canvas.map_data, nova_largura, nova_altura)
        self.canvas.set_map_data(resized, record_history=True)
        self.maps[self.active_map_id] = self.canvas.map_data
        return self.canvas.map_data

    def _apply_tileset_for_map(self, map_data: dict[str, Any]) -> None:
        """Recarrega as paletas e o canvas com os PNGs de tileset e autotile do mapa."""
        tileset_path = self._resolve_tileset_path_for_map(map_data)
        self.tileset_palette.load_tileset(tileset_path, tile_size=self.canvas.tile_size)
        self.canvas.set_tileset_path(tileset_path)

        autotile_path = self._resolve_autotile_path_for_map(map_data)
        self.autotile_palette.load_autotile(autotile_path, tile_size=self.canvas.tile_size)
        self.canvas.set_autotile_path(autotile_path)
        self._applied_tileset_key = self._tileset_key_for_map(map_data)

        if self.autotile_palette.cache.terrain_count > 0:
            selected_terrain = get_terrain_index(self.autotile_palette.selected_tile_id)
            if (
                selected_terrain is None
                or selected_terrain < 0
                or selected_terrain >= self.autotile_palette.cache.terrain_count
            ):
                self.autotile_palette.select_tile(make_autotile_id(0, 0))

        if self.canvas.autotile_enabled and not self.autotile_palette.is_fallback:
            self.canvas.set_active_tile_id(self.autotile_palette.selected_tile_id)
        else:
            self.canvas.set_active_tile_id(self.tileset_palette.selected_tile_id)
        self.minimap.update()

    def _next_map_id(self) -> str:
        while True:
            self._map_counter += 1
            candidate = f"mapa_{self._map_counter:03d}"
            if candidate not in self.maps:
                return candidate

    def create_new_map(
        self,
        parent_id: str | None = None,
        nome: str | None = None,
        largura: int | None = None,
        altura: int | None = None,
        tileset_path: str | None = None,
        autotile_path: str | None = None,
    ) -> dict[str, Any]:
        """Cria um novo mapa raiz ou submapa, adiciona à árvore e o torna ativo."""
        new_id = self._next_map_id()
        map_name = nome or (
            f"Submapa {self._map_counter}" if parent_id else f"Mapa {self._map_counter}"
        )
        width = int(largura) if largura is not None else int(self.canvas.map_data.get("largura", 20))
        height = int(altura) if altura is not None else int(self.canvas.map_data.get("altura", 15))
        tile_size = int(self.canvas.map_data.get("tamanho_tile", DEFAULT_TILE_SIZE))
        tileset_id = str(self.canvas.map_data.get("tileset_id") or DEFAULT_TILESET_ID)

        new_map = create_map(
            map_id=new_id,
            nome=map_name,
            largura=width,
            altura=height,
            tamanho_tile=tile_size,
            tileset_id=tileset_id,
            tileset_path=tileset_path,
            autotile_path=autotile_path,
            parent_id=parent_id,
        )
        self.maps[new_id] = new_map
        self.project_data = add_map_node(
            self.project_data,
            map_id=new_id,
            nome=map_name,
            parent_id=parent_id,
        )
        self.map_tree_panel.populate(
            self.project_data.get("mapas", []),
            active_map_id=new_id,
        )
        self.switch_active_map(new_id)
        return new_map

    def switch_active_map(self, map_id: str) -> None:
        """Alterna o mapa ativo mantendo canvas, minimapa, camadas e inspetor sincronizados."""
        if map_id not in self.maps:
            return
        self._flush_event_inspector_if_active()
        if map_id == self.active_map_id:
            self.maps[self.active_map_id] = self.canvas.map_data
            return
        self.maps[self.active_map_id] = copy.deepcopy(self.canvas.map_data)
        self.active_map_id = map_id
        target_map = self.maps[map_id]
        self.canvas.history.clear()
        self.canvas.selected_event_cell = None
        self.canvas.set_map_data(target_map, record_history=False)
        self.maps[self.active_map_id] = self.canvas.map_data
        self._apply_tileset_for_map(self.canvas.map_data)
        self._on_canvas_event_selection_cleared()
        self.map_tree_panel.select_map(map_id)
        self._update_inspector()

    def configure_map(
        self,
        map_id: str,
        nome: str,
        largura: int,
        altura: int,
        tileset_path: str | None = None,
        autotile_path: str | None = None,
    ) -> dict[str, Any]:
        """Atualiza nome, dimensões, tileset e autotile de um mapa e sincroniza a UI."""
        if map_id not in self.maps:
            raise ValueError(f"Mapa '{map_id}' não encontrado.")
        if map_id == self.active_map_id:
            self._flush_event_inspector_if_active()
            self.maps[map_id] = self.canvas.map_data
        target = self.maps[map_id]
        cur_w = int(target.get("largura", 1))
        cur_h = int(target.get("altura", 1))
        if largura != cur_w or altura != cur_h:
            target = resize_map(target, largura, altura)
        if nome:
            target["nome"] = nome
        target["tileset_path"] = tileset_path
        target["autotile_path"] = autotile_path
        self.maps[map_id] = target
        self.project_data = update_map_node(
            self.project_data,
            map_id=map_id,
            nome=target["nome"],
        )
        self.map_tree_panel.populate(
            self.project_data.get("mapas", []),
            active_map_id=self.active_map_id,
        )
        if map_id == self.active_map_id:
            self.canvas.set_map_data(target, record_history=True)
            self.maps[map_id] = self.canvas.map_data
            self._apply_tileset_for_map(self.canvas.map_data)
            return self.canvas.map_data
        return target

    def open_map_config_dialog(self, map_id: str | None = None) -> MapConfigDialog | None:
        """Abre o diálogo 'Configurar Mapa' para o nó indicado e aplica as alterações."""
        target_id = map_id or self.active_map_id
        if target_id not in self.maps:
            return None
        if target_id == self.active_map_id:
            self._flush_event_inspector_if_active()
            self.maps[target_id] = self.canvas.map_data
        target = self.maps[target_id]
        dialog = MapConfigDialog(
            nome=str(target.get("nome", "")),
            largura=int(target.get("largura", 1)),
            altura=int(target.get("altura", 1)),
            tileset_path=target.get("tileset_path"),
            autotile_path=target.get("autotile_path"),
            parent=self,
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.configure_map(
                map_id=target_id,
                nome=dialog.selected_name() or str(target.get("nome", "")),
                largura=dialog.selected_width(),
                altura=dialog.selected_height(),
                tileset_path=dialog.selected_tileset_path(),
                autotile_path=dialog.selected_autotile_path(),
            )
        return dialog

    def delete_map(self, map_id: str) -> None:
        """Remove um mapa (e descendentes), impedindo excluir o único mapa existente."""
        if len(self.project_data.get("mapas", [])) <= 1:
            return
        self.project_data = remove_map_node(self.project_data, map_id)
        remaining_ids = {m["id"] for m in self.project_data.get("mapas", [])}
        self.maps = {mid: data for mid, data in self.maps.items() if mid in remaining_ids}
        next_active = (
            self.active_map_id
            if self.active_map_id in remaining_ids
            else str(self.project_data["mapa_inicial"])
        )
        self.map_tree_panel.populate(
            self.project_data.get("mapas", []),
            active_map_id=next_active,
        )
        self.switch_active_map(next_active)

    def open_resize_map_dialog(self) -> MapConfigDialog | None:
        """Abre o diálogo unificado 'Configurar Mapa' para o mapa ativo."""
        return self.open_map_config_dialog(self.active_map_id)

    def select_tool(self, tool_id: str) -> None:
        """Ativa uma ferramenta de desenho e sincroniza os botões da barra."""
        self.canvas.set_event_mode(False)
        self.event_mode_action.setChecked(False)
        self.canvas.set_tool(tool_id)
        for tid, action in self.tool_actions.items():
            action.setChecked(tid == tool_id)

    def _update_inspector(self, *_args: Any) -> None:
        if self.canvas.collision_mode:
            mode = f"colisao ({self.canvas.tool})"
        elif self.canvas.event_mode:
            mode = "eventos"
        else:
            mode = self.canvas.tool
        self.inspector_status.setText(
            f"Ferramenta: {mode} | Camada: {self.canvas.active_layer}"
        )
