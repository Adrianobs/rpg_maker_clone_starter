"""Painel de Árvore de Mapas com suporte a hierarquia macro/micro e menu de contexto."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtWidgets import (
    QMenu,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

MAP_ID_ROLE = Qt.ItemDataRole.UserRole


class MapTreePanel(QWidget):
    """Widget com `QTreeWidget` para navegação e gerenciamento da árvore de mapas."""

    map_selected = Signal(str)
    new_map_requested = Signal()
    new_submap_requested = Signal(str)
    configure_map_requested = Signal(str)
    delete_map_requested = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        self.tree = QTreeWidget(self)
        self.tree.setHeaderHidden(True)
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.currentItemChanged.connect(self._on_current_item_changed)
        self.tree.customContextMenuRequested.connect(self._on_context_menu)
        layout.addWidget(self.tree)

        self._items_by_id: dict[str, QTreeWidgetItem] = {}
        self._suppress_selection = False
        self._total_maps = 0

    def populate(
        self,
        nodes: list[dict[str, Any]],
        active_map_id: str | None = None,
    ) -> None:
        """Reconstrói a árvore a partir da lista plana de nós `{id, nome, parent_id}`."""
        self._suppress_selection = True
        try:
            self.tree.clear()
            self._items_by_id.clear()
            self._total_maps = len(nodes)

            for node in nodes:
                map_id = str(node["id"])
                item = QTreeWidgetItem([str(node["nome"])])
                item.setData(0, MAP_ID_ROLE, map_id)
                self._items_by_id[map_id] = item

            for node in nodes:
                map_id = str(node["id"])
                parent_id = node.get("parent_id")
                item = self._items_by_id[map_id]
                if parent_id and str(parent_id) in self._items_by_id:
                    self._items_by_id[str(parent_id)].addChild(item)
                else:
                    self.tree.addTopLevelItem(item)

            self.tree.expandAll()
            if active_map_id and active_map_id in self._items_by_id:
                self.tree.setCurrentItem(self._items_by_id[active_map_id])
        finally:
            self._suppress_selection = False

    def select_map(self, map_id: str) -> None:
        """Seleciona programaticamente um nó na árvore."""
        item = self._items_by_id.get(map_id)
        if item is not None:
            self.tree.setCurrentItem(item)

    def current_map_id(self) -> str | None:
        """Retorna o id do mapa atualmente selecionado na árvore."""
        item = self.tree.currentItem()
        if item is None:
            return None
        value = item.data(0, MAP_ID_ROLE)
        return str(value) if value is not None else None

    def item_for_map(self, map_id: str) -> QTreeWidgetItem | None:
        """Retorna o `QTreeWidgetItem` correspondente ao `map_id`."""
        return self._items_by_id.get(map_id)

    def map_count(self) -> int:
        """Retorna o total de mapas carregados na árvore."""
        return self._total_maps

    def build_context_menu(self, map_id: str | None) -> QMenu:
        """Constrói o menu de contexto para o nó de mapa indicado."""
        menu = QMenu(self)

        action_new_map = menu.addAction("Novo mapa")
        action_new_map.triggered.connect(lambda _checked=False: self.new_map_requested.emit())

        action_new_submap = menu.addAction("Novo submapa")
        action_new_submap.setEnabled(map_id is not None)
        if map_id is not None:
            action_new_submap.triggered.connect(
                lambda _checked=False, mid=map_id: self.new_submap_requested.emit(mid)
            )

        action_configure = menu.addAction("Configurar mapa")
        action_configure.setEnabled(map_id is not None)
        if map_id is not None:
            action_configure.triggered.connect(
                lambda _checked=False, mid=map_id: self.configure_map_requested.emit(mid)
            )

        menu.addSeparator()

        action_delete = menu.addAction("Deletar mapa")
        action_delete.setEnabled(map_id is not None and self._total_maps > 1)
        if map_id is not None:
            action_delete.triggered.connect(
                lambda _checked=False, mid=map_id: self.delete_map_requested.emit(mid)
            )

        return menu

    def _on_current_item_changed(
        self,
        current: QTreeWidgetItem | None,
        _previous: QTreeWidgetItem | None,
    ) -> None:
        if self._suppress_selection or current is None:
            return
        value = current.data(0, MAP_ID_ROLE)
        if value is not None:
            self.map_selected.emit(str(value))

    def _on_context_menu(self, pos: QPoint) -> None:
        item = self.tree.itemAt(pos)
        map_id: str | None = None
        if item is not None:
            self.tree.setCurrentItem(item)
            value = item.data(0, MAP_ID_ROLE)
            if value is not None:
                map_id = str(value)
        menu = self.build_context_menu(map_id)
        menu.exec(self.tree.viewport().mapToGlobal(pos))
