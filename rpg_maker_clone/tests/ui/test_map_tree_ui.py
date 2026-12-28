"""Testes de UI para Árvore de Mapas, menu de contexto, diálogo e troca de tileset."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QTreeWidget

from editor.main_window import EditorMainWindow


def _create_dummy_png(path: Path) -> Path:
    image = QImage(64, 64, QImage.Format.Format_ARGB32)
    image.fill(QColor(40, 140, 60))
    assert image.save(str(path), "PNG")
    return path


def test_map_tree_visible_in_left_sidebar_and_delete_disabled_when_single(qtbot) -> None:
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)

    assert window.left_splitter.indexOf(window.palette_section) < window.left_splitter.indexOf(
        window.map_tree_section
    )
    assert isinstance(window.map_tree_panel.tree, QTreeWidget)
    assert window.map_tree_panel.map_count() == 1

    menu = window.map_tree_panel.build_context_menu(window.active_map_id)
    actions_by_text = {action.text(): action for action in menu.actions() if action.text()}
    assert "Novo mapa" in actions_by_text
    assert "Novo submapa" in actions_by_text
    assert "Configurar mapa" in actions_by_text
    assert "Deletar mapa" in actions_by_text
    assert not actions_by_text["Deletar mapa"].isEnabled()


def test_create_submap_switch_and_configure_syncs_all_panels(qtbot, tmp_path: Path) -> None:
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)

    root_id = window.active_map_id
    submap = window.create_new_map(parent_id=root_id, nome="Caverna")
    sub_id = submap["id"]

    root_item = window.map_tree_panel.item_for_map(root_id)
    sub_item = window.map_tree_panel.item_for_map(sub_id)
    assert root_item is not None
    assert sub_item is not None
    assert sub_item.parent() is root_item

    assert window.canvas.map_data["id"] == sub_id
    assert window.minimap.map_data is window.canvas.map_data
    assert not window.event_inspector.isVisible()

    png_path = _create_dummy_png(tmp_path / "caverna.png")
    window.configure_map(
        map_id=sub_id,
        nome="Caverna Escura",
        largura=24,
        altura=18,
        tileset_path=str(png_path),
    )
    assert window.map_tree_panel.item_for_map(sub_id).text(0) == "Caverna Escura"
    assert window.canvas.map_data["largura"] == 24
    assert window.canvas.map_data["altura"] == 18
    assert window.minimap.map_data["largura"] == 24
    assert window.minimap.map_data["altura"] == 18
    assert window.canvas.map_data["tileset_path"] == str(png_path)
    assert not window.canvas.tileset_cache.is_fallback
    assert window.canvas.tileset_cache.get_tile_pixmap(0) is not None

    # Troca para o mapa raiz e volta para submapa com PNG inexistente sem exceção
    window.configure_map(
        map_id=root_id,
        nome="Mapa Raiz",
        largura=12,
        altura=10,
        tileset_path=str(tmp_path / "nao_existe.png"),
    )
    window.switch_active_map(root_id)
    assert window.canvas.map_data["id"] == root_id
    assert window.minimap.map_data is window.canvas.map_data
    assert not window.event_inspector.isVisible()
