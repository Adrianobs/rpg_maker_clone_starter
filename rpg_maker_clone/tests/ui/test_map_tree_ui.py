"""Testes de UI para Árvore de Mapas, menu de contexto, diálogo e troca de tileset."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QPoint, Qt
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


def test_edits_preserved_when_configuring_active_map_and_sync_refs(
    qtbot,
    tmp_path: Path,
) -> None:
    """Edições de tiles e evento pendente no mapa ativo são preservadas ao configurar mapa."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)

    canvas = window.canvas
    ts = canvas.tile_size

    # Pinta tile via clique real no canvas
    canvas.set_active_tile_id(3)
    qtbot.mouseClick(
        canvas,
        Qt.MouseButton.LeftButton,
        pos=QPoint(2 * ts + ts // 2, 1 * ts + ts // 2),
    )
    assert canvas.map_data["camadas"][0]["dados"][1][2] == 3

    # Cria evento via duplo clique real e altera sprite sem confirmar manualmente
    window.event_mode_action.setChecked(True)
    qtbot.mouseDClick(
        canvas,
        Qt.MouseButton.LeftButton,
        pos=QPoint(1 * ts + ts // 2, 1 * ts + ts // 2),
    )
    assert window.event_inspector.isVisible() is True
    window.event_inspector.sprite_input.setFocus()
    window.event_inspector.sprite_input.setText("assets/sprites/heroi.png")

    png_path = _create_dummy_png(tmp_path / "tematico.png")
    window.configure_map(
        map_id=window.active_map_id,
        nome="Mapa Configurado",
        largura=18,
        altura=14,
        tileset_path=str(png_path),
    )

    assert window.maps[window.active_map_id] is window.canvas.map_data
    assert window.minimap.map_data is window.canvas.map_data
    assert len(window.layer_panel.layers) == len(window.canvas.map_data["camadas"])
    assert window.canvas.map_data["camadas"][0]["dados"][1][2] == 3
    assert window.canvas.events[(1, 1)]["sprite"] == "assets/sprites/heroi.png"
    assert window.event_inspector.pos_x_spin.maximum() == 17
    assert window.event_inspector.pos_y_spin.maximum() == 13


def test_switch_active_map_isolates_history_and_flushes_pending_event_edits(qtbot) -> None:
    """Trocar de mapa limpa canvas.history e faz flush do EventInspector antes da troca."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)

    map_a_id = window.active_map_id
    canvas = window.canvas
    ts = canvas.tile_size

    # Edita tile e evento pendente no mapa A
    canvas.set_active_tile_id(4)
    qtbot.mouseClick(
        canvas,
        Qt.MouseButton.LeftButton,
        pos=QPoint(1 * ts + ts // 2, 1 * ts + ts // 2),
    )
    assert canvas.history.can_undo is True

    window.event_mode_action.setChecked(True)
    qtbot.mouseDClick(
        canvas,
        Qt.MouseButton.LeftButton,
        pos=QPoint(2 * ts + ts // 2, 2 * ts + ts // 2),
    )
    window.event_inspector.sprite_input.setFocus()
    window.event_inspector.sprite_input.setText("assets/sprites/npc_a.png")

    # Cria mapa B (troca automaticamente) e aciona Ctrl+Z real no canvas
    map_b = window.create_new_map(nome="Mapa B")
    map_b_id = map_b["id"]
    assert window.active_map_id == map_b_id
    assert window.maps[map_b_id] is window.canvas.map_data
    assert window.minimap.map_data is window.canvas.map_data
    assert canvas.history.can_undo is False

    canvas.setFocus()
    qtbot.keyClick(canvas, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    assert canvas.map_data["id"] == map_b_id
    assert canvas.map_data["camadas"][0]["dados"][1][1] == -1

    # Volta para mapa A e confirma que tanto o tile quanto o sprite pendente foram preservados
    window.switch_active_map(map_a_id)
    assert window.maps[map_a_id] is window.canvas.map_data
    assert window.canvas.map_data["camadas"][0]["dados"][1][1] == 4
    assert window.canvas.events[(2, 2)]["sprite"] == "assets/sprites/npc_a.png"
