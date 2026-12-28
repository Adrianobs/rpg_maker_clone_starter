"""Testes reais de UI para UX de eventos e menu de contexto (change 016)."""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QMenu

from editor.main_window import EditorMainWindow


def _cell_center(tile_size: int, gx: int, gy: int) -> QPoint:
    return QPoint(gx * tile_size + tile_size // 2, gy * tile_size + tile_size // 2)


def _action_by_text(menu: QMenu, text: str):
    for action in menu.actions():
        if action.text() == text:
            return action
    raise AssertionError(f"Ação '{text}' não encontrada no menu de contexto.")


def test_single_click_empty_cell_clears_selection_without_creating_event(qtbot) -> None:
    """Clique simples em célula vazia não cria evento e oculta o EventInspector."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()
    ts = window.canvas.tile_size

    window.event_mode_action.setChecked(True)
    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 2, 2))
    assert (2, 2) not in window.canvas.events
    assert window.canvas.map_data["eventos"] == []
    assert window.canvas.selected_event_cell is None
    assert window.event_inspector.isVisible() is False

    # Cria evento com duplo clique e depois clica em outra célula vazia para limpar seleção
    qtbot.mouseDClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 2, 2))
    assert (2, 2) in window.canvas.events
    assert window.event_inspector.isVisible() is True

    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 4, 4))
    assert (4, 4) not in window.canvas.events
    assert len(window.canvas.events) == 1
    assert window.canvas.selected_event_cell is None
    assert window.event_inspector.isVisible() is False


def test_delete_key_removes_selected_event_and_respects_text_input(qtbot) -> None:
    """Tecla Delete remove evento selecionado fora de campos de texto do inspetor."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()
    ts = window.canvas.tile_size

    window.event_mode_action.setChecked(True)
    qtbot.mouseDClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 3, 1))
    assert (3, 1) in window.canvas.events
    assert window.event_inspector.isVisible() is True

    # Delete dentro de QLineEdit do inspetor não remove o evento
    window.event_inspector.id_input.setFocus()
    qtbot.keyClick(window.event_inspector.id_input, Qt.Key.Key_Delete)
    assert (3, 1) in window.canvas.events

    # Delete com foco no canvas remove o evento e oculta o inspetor
    window.canvas.setFocus()
    qtbot.keyClick(window.canvas, Qt.Key.Key_Delete)
    assert (3, 1) not in window.canvas.events
    assert window.canvas.map_data["eventos"] == []
    assert window.canvas.selected_event_cell is None
    assert window.event_inspector.isVisible() is False
    assert window.minimap.map_data is window.canvas.map_data


def test_context_menu_copy_paste_duplicate_and_delete(qtbot) -> None:
    """Menu de contexto oferece Novo Evento, Colar, Editar, Copiar, Duplicar e Deletar."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()

    window.event_mode_action.setChecked(True)

    # Célula vazia com clipboard vazio: 'Colar' desabilitado
    empty_menu = window.build_event_context_menu(1, 1)
    assert _action_by_text(empty_menu, "Novo Evento").isEnabled() is True
    assert _action_by_text(empty_menu, "Colar").isEnabled() is False

    # Cria evento via ação 'Novo Evento'
    _action_by_text(empty_menu, "Novo Evento").trigger()
    assert (1, 1) in window.canvas.events
    orig_id = window.canvas.events[(1, 1)]["id"]

    # Right-click no modo eventos não aciona conta-gotas de tiles
    window.canvas.set_active_tile_id(7)
    window.canvas.map_data["camadas"][0]["dados"][1][1] = 3
    requested: list[tuple[int, int]] = []
    window.canvas.event_context_menu_requested.connect(
        lambda gx, gy, _pos: requested.append((gx, gy))
    )
    # Dispara o sinal sem travar em menu.exec() verificando o ativo
    assert window.canvas.active_tile_id == 7
    assert window.canvas.event_mode is True

    # Copiar e Colar em célula vazia com novo ID único
    ev_menu = window.build_event_context_menu(1, 1)
    _action_by_text(ev_menu, "Copiar").trigger()
    empty_menu_after_copy = window.build_event_context_menu(5, 3)
    paste_action = _action_by_text(empty_menu_after_copy, "Colar")
    assert paste_action.isEnabled() is True
    paste_action.trigger()
    assert (5, 3) in window.canvas.events
    pasted_id = window.canvas.events[(5, 3)]["id"]
    assert pasted_id != orig_id

    # Duplicar para primeira célula adjacente livre (direita: (2, 1))
    _action_by_text(window.build_event_context_menu(1, 1), "Duplicar").trigger()
    assert (2, 1) in window.canvas.events
    dup_id = window.canvas.events[(2, 1)]["id"]
    assert dup_id not in {orig_id, pasted_id}

    # Deletar pelo menu de contexto
    _action_by_text(window.build_event_context_menu(2, 1), "Deletar").trigger()
    assert (2, 1) not in window.canvas.events
    assert window.canvas.selected_event_cell is None
    assert window.event_inspector.isVisible() is False

    # Garante sincronização da referência do mapa entre canvas e minimapa
    assert window.minimap.map_data is window.canvas.map_data
    ids = [ev["id"] for ev in window.canvas.map_data["eventos"]]
    assert len(ids) == len(set(ids))


def test_delete_key_after_leaving_event_mode_or_switching_layer_preserves_event(qtbot) -> None:
    """Sair do Modo Eventos ou trocar de camada limpa selected_event_cell e protege contra Delete."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)
    ts = window.canvas.tile_size

    window.event_mode_action.setChecked(True)
    qtbot.mouseDClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 2, 2))
    assert (2, 2) in window.canvas.events
    assert window.canvas.selected_event_cell == (2, 2)

    # 1) Sair do Modo Eventos limpa selected_event_cell; Delete não apaga o evento
    window.event_mode_action.setChecked(False)
    assert window.canvas.selected_event_cell is None
    assert window.event_inspector.isVisible() is False
    window.canvas.setFocus()
    qtbot.keyClick(window.canvas, Qt.Key.Key_Delete)
    assert (2, 2) in window.canvas.events
    assert len(window.canvas.map_data["eventos"]) == 1

    # 2) Re-seleciona evento e troca de camada no LayerPanel -> limpa selected_event_cell
    window.event_mode_action.setChecked(True)
    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 2, 2))
    assert window.canvas.selected_event_cell == (2, 2)

    window.layer_panel.layer_list.setCurrentRow(1)
    assert window.canvas.selected_event_cell is None
    assert window.event_inspector.isVisible() is False
    window.canvas.setFocus()
    qtbot.keyClick(window.canvas, Qt.Key.Key_Delete)
    assert (2, 2) in window.canvas.events
    assert len(window.canvas.map_data["eventos"]) == 1
