"""Testes de UI para o redesign da interface com barra lateral esquerda única."""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt

from editor.main_window import EditorMainWindow


def test_toolbar_icons_and_tooltips(qtbot) -> None:
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()

    expected_tools = (
        "pencil",
        "eraser",
        "bucket",
        "rectangle",
        "circle",
        "triangle",
        "polygon",
        "select",
    )
    for tool_id in expected_tools:
        action = window.tool_actions[tool_id]
        assert not action.icon().isNull(), f"Ferramenta {tool_id} sem ícone"
        assert action.toolTip().strip(), f"Ferramenta {tool_id} sem tooltip"

    assert not window.undo_action.icon().isNull()
    assert window.undo_action.toolTip().strip()
    assert not window.redo_action.icon().isNull()
    assert window.redo_action.toolTip().strip()


def test_single_left_sidebar_and_splitter_resize(qtbot) -> None:
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()

    assert not hasattr(window, "right_splitter")
    assert window.main_splitter.count() == 2
    assert window.main_splitter.widget(0) is window.left_splitter
    assert window.main_splitter.widget(1) is window.canvas_scroll
    assert window.left_splitter.count() == 5

    # Redimensiona o divisor horizontal e valida atualização das larguras
    window.main_splitter.setSizes([380, 1220])
    qtbot.wait(20)
    sizes = window.main_splitter.sizes()
    assert sizes[0] > 0
    assert sizes[1] > 0
    assert window.minimap.map_data is window.canvas.map_data


def test_collapsible_sections_independent_toggle(qtbot) -> None:
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()

    sections = (
        window.palette_section,
        window.map_tree_section,
        window.layers_section,
        window.minimap_section,
        window.inspector_section,
    )
    for section in sections:
        assert not section.is_collapsed()
        assert section.content_area.isVisible()

    # Minimiza apenas a seção de Minimapa
    qtbot.mouseClick(window.minimap_section.toggle_button, Qt.MouseButton.LeftButton)
    assert window.minimap_section.is_collapsed()
    assert not window.minimap_section.content_area.isVisible()

    # Demais seções permanecem expandidas
    for other in (
        window.palette_section,
        window.map_tree_section,
        window.layers_section,
        window.inspector_section,
    ):
        assert not other.is_collapsed()
        assert other.content_area.isVisible()

    # Expande novamente
    qtbot.mouseClick(window.minimap_section.toggle_button, Qt.MouseButton.LeftButton)
    assert not window.minimap_section.is_collapsed()
    assert window.minimap_section.content_area.isVisible()


def test_event_inspector_contextual_visibility(qtbot) -> None:
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()

    # Oculto inicialmente sem evento selecionado
    assert not window.event_inspector.isVisible()

    # Ativa modo de eventos e dá duplo clique em uma célula para criar/selecionar evento
    window.event_mode_action.trigger()
    tile_pos = QPoint(window.canvas.tile_size * 2 + 8, window.canvas.tile_size * 2 + 8)
    qtbot.mouseDClick(window.canvas, Qt.MouseButton.LeftButton, pos=tile_pos)

    assert window.event_inspector.isVisible()
    assert window.event_inspector.isEnabled()

    # Trocar de camada oculta o EventInspector automaticamente
    item_rect = window.layer_panel.layer_list.visualItemRect(
        window.layer_panel.layer_list.item(1)
    )
    qtbot.mouseClick(
        window.layer_panel.layer_list.viewport(),
        Qt.MouseButton.LeftButton,
        pos=item_rect.center(),
    )
    assert not window.event_inspector.isVisible()
    assert not window.event_inspector.isEnabled()

    # Seleciona novamente o evento e sai do modo de eventos -> oculta automaticamente
    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=tile_pos)
    assert window.event_inspector.isVisible()

    window.select_tool("pencil")
    assert not window.event_inspector.isVisible()
    assert not window.event_inspector.isEnabled()
