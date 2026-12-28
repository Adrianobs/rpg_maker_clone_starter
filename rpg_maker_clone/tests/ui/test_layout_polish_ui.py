"""Testes reais de UI (pytest-qt) para o polimento de layout do editor (change 021)."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QPoint, QSize, Qt
from PySide6.QtGui import QIcon

from core.autotile import make_autotile_id
from core.drawing_tools import EMPTY_TILE
from core.map_data import DEFAULT_TILE_SIZE, create_map
from editor.main_window import EditorMainWindow
from editor.tileset_palette import AutotilePalette


def _cell_center(tile_size: int, gx: int, gy: int) -> QPoint:
    return QPoint(gx * tile_size + tile_size // 2, gy * tile_size + tile_size // 2)


def _mean_visible_lightness(icon: QIcon, state: QIcon.State) -> float:
    image = icon.pixmap(QSize(24, 24), QIcon.Mode.Normal, state).toImage()
    values: list[int] = []
    for y in range(image.height()):
        for x in range(image.width()):
            color = image.pixelColor(x, y)
            if color.alpha() > 128:
                values.append(color.lightness())
    assert values, "Ícone não possui pixels visíveis"
    return sum(values) / len(values)


def test_toolbar_inactive_icons_high_contrast_and_active_highlight(qtbot) -> None:
    """Valida alto contraste dos ícones inativos sobre tema escuro e destaque do ativo."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)

    actions = [*window.tool_actions.values(), window.undo_action, window.redo_action]
    for action in actions:
        assert not action.icon().isNull()
        assert action.toolTip().strip()
        inactive_lightness = _mean_visible_lightness(action.icon(), QIcon.State.Off)
        active_lightness = _mean_visible_lightness(action.icon(), QIcon.State.On)
        assert inactive_lightness >= 180.0
        assert active_lightness >= inactive_lightness

    # Alterna ferramenta clicando no botão real da toolbar
    eraser_action = window.tool_actions["eraser"]
    eraser_btn = window.main_toolbar.widgetForAction(eraser_action)
    assert eraser_btn is not None
    qtbot.mouseClick(eraser_btn, Qt.MouseButton.LeftButton)

    assert eraser_action.isChecked() is True
    assert window.tool_actions["pencil"].isChecked() is False
    assert window.canvas.tool == "eraser"
    assert "QToolButton:checked" in window.main_toolbar.styleSheet()


def test_responsive_tileset_and_autotile_palettes_without_horizontal_scroll(qtbot) -> None:
    """Valida ScrollBarAlwaysOff na horizontal e recálculo dinâmico de colunas ao redimensionar."""
    mapa = create_map("resp_ui", "Mapa Responsivo", largura=8, altura=6)
    window = EditorMainWindow(map_data=mapa)
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)

    assert (
        window.tileset_palette.horizontalScrollBarPolicy()
        == Qt.ScrollBarPolicy.ScrollBarAlwaysOff
    )
    assert (
        window.autotile_palette.horizontalScrollBarPolicy()
        == Qt.ScrollBarPolicy.ScrollBarAlwaysOff
    )
    assert (
        window.collision_palette.scroll.horizontalScrollBarPolicy()
        == Qt.ScrollBarPolicy.ScrollBarAlwaysOff
    )

    # Barra lateral estreita (260px) -> quebra para menos de 8 colunas sem rolagem horizontal
    window.main_splitter.setSizes([260, 1340])
    qtbot.wait(30)
    narrow_cols = window.tileset_palette.display_cols
    assert narrow_cols < 8
    assert window.tileset_palette.grid.width() <= window.tileset_palette.viewport().width()

    # Clique real no tile_id = 11 na grade estreita preserva o mapeamento lógico do tile
    ts = window.canvas.tile_size
    tile_col, tile_row = 11 % narrow_cols, 11 // narrow_cols
    qtbot.mouseClick(
        window.tileset_palette.grid,
        Qt.MouseButton.LeftButton,
        pos=_cell_center(ts, tile_col, tile_row),
    )
    assert window.tileset_palette.selected_tile_id == 11
    assert window.canvas.active_tile_id == 11

    # Alarga a barra lateral (420px) -> recalcula colunas para 8
    window.main_splitter.setSizes([420, 1180])
    qtbot.wait(30)
    wide_cols = window.tileset_palette.display_cols
    assert wide_cols > narrow_cols
    assert wide_cols == 8
    assert window.tileset_palette.grid.width() <= window.tileset_palette.viewport().width()

    # AutotilePalette isolada também recalcula colunas ao estreitar (< 128px) mantendo tile_id
    autotile_path = Path("assets") / "tilesets" / "autotile_padrao.png"
    auto_palette = AutotilePalette(tile_size=DEFAULT_TILE_SIZE, autotile_path=autotile_path)
    qtbot.addWidget(auto_palette)
    auto_palette.resize(100, 260)
    auto_palette.show()
    qtbot.waitExposed(auto_palette)

    assert auto_palette.horizontalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAlwaysOff
    narrow_auto_cols = auto_palette.display_cols
    assert narrow_auto_cols < 4
    assert auto_palette.grid.width() <= auto_palette.viewport().width()

    # Terreno 1, máscara 0 corresponde ao índice linear 16
    target_col, target_row = 16 % narrow_auto_cols, 16 // narrow_auto_cols
    qtbot.mouseClick(
        auto_palette.grid,
        Qt.MouseButton.LeftButton,
        pos=_cell_center(DEFAULT_TILE_SIZE, target_col, target_row),
    )
    assert auto_palette.selected_tile_id == make_autotile_id(1, 0)

    auto_palette.resize(200, 260)
    qtbot.wait(30)
    assert auto_palette.display_cols == 4


def test_seven_icon_layer_bar_above_palette_and_mode_switching(qtbot) -> None:
    """Valida barra de 7 ícones acima da paleta, tooltips, troca de modos e sincronização."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)

    # Posicionada diretamente acima da paleta de tiles na barra lateral esquerda
    layers_idx = window.left_splitter.indexOf(window.layers_section)
    palette_idx = window.left_splitter.indexOf(window.palette_section)
    assert layers_idx == 0
    assert palette_idx == 1
    assert window.layers_section.y() < window.palette_section.y()

    # Exatamente 7 ícones (5 camadas + Eventos + Colisão), todos com ícone e tooltip
    assert len(window.layer_panel.icon_buttons) == 7
    for btn in window.layer_panel.icon_buttons:
        assert btn.isVisible()
        assert not btn.icon().isNull()
        assert btn.toolTip().strip()

    assert window.layer_panel.layer_buttons[0].isChecked() is True
    assert window.layer_panel.active_mode == "layer"

    # Clica na camada 2 (índice 2)
    qtbot.mouseClick(window.layer_panel.layer_buttons[2], Qt.MouseButton.LeftButton)
    assert window.canvas.active_layer == 2
    assert window.canvas.event_mode is False
    assert window.canvas.collision_mode is False
    assert window.layer_panel.layer_buttons[2].isChecked() is True

    # Controles de visibilidade, opacidade e trava sincronizados com map_data e bloqueio no canvas
    window.layer_panel.visible_checkbox.setChecked(False)
    window.layer_panel.opacity_slider.setValue(55)
    window.layer_panel.locked_checkbox.setChecked(True)
    camada_2 = window.canvas.map_data["camadas"][2]
    assert camada_2["visivel"] is False
    assert camada_2["opacidade"] == 0.55
    assert camada_2["travada"] is True

    ts = window.canvas.tile_size
    window.canvas.set_active_tile_id(4)
    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 1, 1))
    assert window.canvas.map_data["camadas"][2]["dados"][1][1] == EMPTY_TILE

    # Clica no ícone de Eventos -> ativa modo eventos exclusivamente
    qtbot.mouseClick(window.layer_panel.events_button, Qt.MouseButton.LeftButton)
    assert window.canvas.event_mode is True
    assert window.canvas.collision_mode is False
    assert window.layer_panel.events_button.isChecked() is True
    assert window.layer_panel.active_mode == "events"
    assert window.event_mode_action.isChecked() is True

    # Cria evento no canvas
    qtbot.mouseDClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 2, 2))
    assert window.canvas.selected_event_cell == (2, 2)

    # Clica no ícone de Colisão -> limpa selected_event_cell e ativa modo colisão
    qtbot.mouseClick(window.layer_panel.collision_button, Qt.MouseButton.LeftButton)
    assert window.canvas.collision_mode is True
    assert window.canvas.event_mode is False
    assert window.canvas.selected_event_cell is None
    assert window.layer_panel.collision_button.isChecked() is True
    assert window.layer_panel.active_mode == "collision"
    assert window.collision_palette.isVisible() is True

    # Volta para camada 0 -> desativa colisão e mantém sincronização global
    qtbot.mouseClick(window.layer_panel.layer_buttons[0], Qt.MouseButton.LeftButton)
    assert window.canvas.active_layer == 0
    assert window.canvas.collision_mode is False
    assert window.canvas.event_mode is False
    assert window.tileset_palette.isVisible() is True
    assert window.minimap.map_data is window.canvas.map_data
    assert window.layer_panel.current_layer_index() == window.canvas.active_layer
    assert window.event_inspector.pos_x_spin.maximum() == window.canvas.map_data["largura"] - 1


def test_event_inspector_and_section_completely_hidden_without_selection(qtbot) -> None:
    """Valida que inspector_section e EventInspector somem totalmente sem evento selecionado."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)

    inspector_idx = window.left_splitter.indexOf(window.inspector_section)
    assert window.inspector_section.isVisible() is False
    assert window.event_inspector.isVisible() is False
    assert window.left_splitter.sizes()[inspector_idx] == 0

    ts = window.canvas.tile_size
    # Entra na camada de Eventos e cria evento -> seção e inspetor tornam-se visíveis
    qtbot.mouseClick(window.layer_panel.events_button, Qt.MouseButton.LeftButton)
    qtbot.mouseDClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 2, 2))
    assert window.inspector_section.isVisible() is True
    assert window.event_inspector.isVisible() is True
    assert window.event_inspector.isEnabled() is True
    assert window.left_splitter.sizes()[inspector_idx] > 0

    # Clique em célula vazia desseleciona -> ambos ocultos
    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 4, 4))
    assert window.canvas.selected_event_cell is None
    assert window.inspector_section.isVisible() is False
    assert window.event_inspector.isVisible() is False

    # Re-seleciona e deleta com Delete -> ambos ocultos
    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 2, 2))
    assert window.inspector_section.isVisible() is True
    window.canvas.setFocus()
    qtbot.keyClick(window.canvas, Qt.Key.Key_Delete)
    assert window.canvas.selected_event_cell is None
    assert window.inspector_section.isVisible() is False
    assert window.event_inspector.isVisible() is False

    # Cria outro evento e troca para camada de tiles -> ambos ocultos
    qtbot.mouseDClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 3, 3))
    assert window.inspector_section.isVisible() is True
    qtbot.mouseClick(window.layer_panel.layer_buttons[1], Qt.MouseButton.LeftButton)
    assert window.inspector_section.isVisible() is False
    assert window.event_inspector.isVisible() is False

    # Re-seleciona na camada de Eventos e troca para Colisão -> ambos ocultos
    qtbot.mouseClick(window.layer_panel.events_button, Qt.MouseButton.LeftButton)
    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 3, 3))
    assert window.inspector_section.isVisible() is True
    qtbot.mouseClick(window.layer_panel.collision_button, Qt.MouseButton.LeftButton)
    assert window.inspector_section.isVisible() is False
    assert window.event_inspector.isVisible() is False

    # Re-seleciona e cria novo mapa -> ambos ocultos e estado sincronizado
    qtbot.mouseClick(window.layer_panel.events_button, Qt.MouseButton.LeftButton)
    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 3, 3))
    assert window.inspector_section.isVisible() is True
    window.create_new_map(nome="Mapa Limpo")
    assert window.inspector_section.isVisible() is False
    assert window.event_inspector.isVisible() is False
    assert window.minimap.map_data is window.canvas.map_data
    assert window.layer_panel.current_layer_index() == window.canvas.active_layer
