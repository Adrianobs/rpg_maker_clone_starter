"""Testes de interface (pytest-qt) para a paleta PNG vertical e fallback seguro."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QPoint, Qt

from core.autotile import (
    AUTOTILE_ID_BASE,
    BIT_EAST,
    BIT_NORTH,
    BIT_NORTHEAST,
    BIT_NORTHWEST,
    BIT_SOUTH,
    BIT_SOUTHEAST,
    BIT_SOUTHWEST,
    BIT_WEST,
    get_autotile_mask,
    make_autotile_id,
)
from core.drawing_tools import EMPTY_TILE
from core.map_data import DEFAULT_TILE_SIZE, create_map
from editor.main_window import EditorMainWindow
from editor.tileset_palette import TilesetPalette


def test_tileset_palette_carrega_png_e_seleciona_tile(qtbot) -> None:  # type: ignore[no-untyped-def]
    png_path = Path("assets") / "tilesets" / "tileset_padrao.png"
    palette = TilesetPalette(tile_size=DEFAULT_TILE_SIZE, tileset_path=png_path)
    qtbot.addWidget(palette)

    assert palette.is_fallback is False
    assert palette.cache.spec is not None
    assert palette.cache.spec.total_tiles == 104

    selected: list[int] = []
    palette.tile_selected.connect(selected.append)
    palette.select_tile(5)

    assert palette.selected_tile_id == 5
    assert selected == [5]


def test_tileset_palette_fallback_sem_arquivo(qtbot, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
    missing = tmp_path / "inexistente.png"
    palette = TilesetPalette(tile_size=DEFAULT_TILE_SIZE, tileset_path=missing)
    qtbot.addWidget(palette)

    assert palette.is_fallback is True
    assert palette.cache.get_tile_pixmap(0) is None


def test_editor_loads_default_png_for_create_map_and_paints_via_mouse_click(
    qtbot,
    tmp_path: Path,
) -> None:
    """Regressão: create_map() carrega tileset_padrao.png real e clique na paleta sincroniza canvas."""
    mapa = create_map("ts_real", "Mapa PNG Real", largura=6, altura=5)
    window = EditorMainWindow(map_data=mapa)
    qtbot.addWidget(window)
    window.show()

    assert window.tileset_palette.is_fallback is False
    assert window.canvas.tileset_cache.is_fallback is False

    ts = window.canvas.tile_size
    # Clica com mouse real no tile fixo 11 na paleta unificada
    cols = window.tileset_palette.display_cols
    slot_11 = window.tileset_palette.autotile_count + 11
    qtbot.mouseClick(
        window.tileset_palette.grid,
        Qt.MouseButton.LeftButton,
        pos=_cell_center(ts, slot_11 % cols, slot_11 // cols),
    )
    assert window.tileset_palette.selected_tile_id == 11
    assert window.canvas.active_tile_id == 11
    assert window.canvas.tileset_cache.get_tile_pixmap(11) is not None

    # Pinta no canvas com clique real
    qtbot.mouseClick(
        window.canvas,
        Qt.MouseButton.LeftButton,
        pos=QPoint(2 * ts + ts // 2, 2 * ts + ts // 2),
    )
    assert window.canvas.map_data["camadas"][0]["dados"][2][2] == 11

    # Carregar um tileset inválido/menor (fallback 16 tiles) após selecionar tile 25 reajusta para 0
    window.tileset_palette.select_tile(25)
    assert window.canvas.active_tile_id == 25
    window.load_tileset_file(tmp_path / "ausente.png")
    assert window.tileset_palette.is_fallback is True
    assert window.canvas.tileset_cache.is_fallback is True
    assert window.tileset_palette.selected_tile_id == 0
    assert window.canvas.active_tile_id == 0


def _cell_center(tile_size: int, gx: int, gy: int) -> QPoint:
    return QPoint(gx * tile_size + tile_size // 2, gy * tile_size + tile_size // 2)


def test_autotile_palette_integrated_paint_drag_rect_rgba_and_sync(
    qtbot,
    tmp_path: Path,
) -> None:
    """Valida AutotilePalette real no EditorMainWindow, clique/arraste/retângulo, RGBA e sync."""
    mapa = create_map("auto_ui", "Mapa Autotile UI", largura=6, altura=5)
    window = EditorMainWindow(map_data=mapa)
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)

    assert window.canvas.tile_size == DEFAULT_TILE_SIZE
    assert window.tileset_palette.isVisible() is True
    assert window.collision_palette.isVisible() is False
    assert window.tileset_palette.is_autotile_fallback is False
    assert window.canvas.tileset_cache.autotile_cache.is_fallback is False
    assert window.tileset_palette.autotile_count >= 10

    # Modo Editar Colisão sobrepõe a paleta unificada e restaura ao sair
    window.collision_mode_action.trigger()
    qtbot.wait(20)
    assert window.collision_palette.isVisible() is True
    assert window.tileset_palette.isVisible() is False

    window.collision_mode_action.trigger()
    qtbot.wait(20)
    assert window.collision_palette.isVisible() is False
    assert window.tileset_palette.isVisible() is True

    # Terreno base (grama) possui transição suave sem borda transparente
    iso_pm = window.canvas.tileset_cache.get_tile_pixmap(make_autotile_id(0, 0))
    assert iso_pm is not None
    assert iso_pm.toImage().pixelColor(0, 0).alpha() == 255
    # Elemento de sobreposição (árvores, índice 9) preserva transparência RGBA real
    overlay_pm = window.canvas.tileset_cache.get_tile_pixmap(make_autotile_id(9, 0))
    assert overlay_pm is not None
    assert overlay_pm.toImage().pixelColor(0, 0).alpha() == 0

    ts = window.canvas.tile_size
    palette_cols = window.tileset_palette.display_cols

    # 1) Clique simples com representante do terreno 0 (slot 0) na paleta unificada
    qtbot.mouseClick(
        window.tileset_palette.grid,
        Qt.MouseButton.LeftButton,
        pos=_cell_center(ts, 0, 0),
    )
    assert window.canvas.autotile_enabled is True
    assert window.tileset_palette.selected_tile_id >= AUTOTILE_ID_BASE
    assert window.tileset_palette.selected_tile_id == make_autotile_id(0, 0)
    assert window.canvas.active_tile_id == make_autotile_id(0, 0)

    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 1, 1))
    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 1, 2))

    # 2) Arraste contínuo com representante do terreno 1 (slot 1) encostando no terreno 0
    qtbot.mouseClick(
        window.tileset_palette.grid,
        Qt.MouseButton.LeftButton,
        pos=_cell_center(ts, 1 % palette_cols, 1 // palette_cols),
    )
    assert window.tileset_palette.selected_tile_id == make_autotile_id(1, 0)
    assert window.canvas.active_tile_id == make_autotile_id(1, 0)

    qtbot.mousePress(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 2, 1))
    qtbot.mouseMove(window.canvas, pos=_cell_center(ts, 2, 2))
    qtbot.mouseRelease(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 2, 2))

    layer0 = window.canvas.map_data["camadas"][0]["dados"]
    assert get_autotile_mask(layer0[1][1]) == BIT_SOUTH
    assert get_autotile_mask(layer0[2][1]) == BIT_NORTH
    assert get_autotile_mask(layer0[1][2]) == BIT_SOUTH
    assert get_autotile_mask(layer0[2][2]) == BIT_NORTH

    # 3) Ferramenta Retângulo com representante do terreno 2 (slot 2) encostando no terreno 1
    window.tool_actions["rectangle"].trigger()
    assert window.canvas.tool == "rectangle"
    qtbot.mouseClick(
        window.tileset_palette.grid,
        Qt.MouseButton.LeftButton,
        pos=_cell_center(ts, 2 % palette_cols, 2 // palette_cols),
    )
    assert window.tileset_palette.selected_tile_id == make_autotile_id(2, 0)
    assert window.canvas.active_tile_id == make_autotile_id(2, 0)

    qtbot.mousePress(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 3, 1))
    qtbot.mouseMove(window.canvas, pos=_cell_center(ts, 4, 2))
    qtbot.mouseRelease(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 4, 2))

    # Retângulo 2x2 de terreno 2 forma bordas internas perfeitas (8-vizinhos) sem puxar terreno 1
    assert layer0[1][3] == make_autotile_id(2, BIT_EAST | BIT_SOUTH | BIT_SOUTHEAST)
    assert layer0[1][4] == make_autotile_id(2, BIT_WEST | BIT_SOUTH | BIT_SOUTHWEST)
    assert layer0[2][3] == make_autotile_id(2, BIT_NORTH | BIT_EAST | BIT_NORTHEAST)
    assert layer0[2][4] == make_autotile_id(2, BIT_NORTH | BIT_WEST | BIT_NORTHWEST)
    # Vizinhos de terreno 1 permanecem isolados
    assert layer0[1][2] == make_autotile_id(1, BIT_SOUTH)
    assert layer0[2][2] == make_autotile_id(1, BIT_NORTH)

    # Um único Ctrl+Z desfaz todo o retângulo de autotile mantendo terreno 1 intacto
    window.canvas.setFocus()
    qtbot.keyClick(window.canvas, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    assert (layer0[1][3], layer0[1][4], layer0[2][3], layer0[2][4]) == (
        EMPTY_TILE,
        EMPTY_TILE,
        EMPTY_TILE,
        EMPTY_TILE,
    )
    assert layer0[1][2] == make_autotile_id(1, BIT_SOUTH)
    assert layer0[2][2] == make_autotile_id(1, BIT_NORTH)

    # 4) Renderização RGBA de camada superior (objeto único RGBA) sobre camada inferior (grama autotile)
    window.tool_actions["pencil"].trigger()
    qtbot.wait(20)
    assert window.tileset_palette.isVisible() is True

    # Pinta piso de grama (autotile terreno 0, slot 0) na camada 0 em (0, 0)
    qtbot.mouseClick(
        window.tileset_palette.grid,
        Qt.MouseButton.LeftButton,
        pos=_cell_center(ts, 0, 0),
    )
    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 0, 0))
    grass_tile_id = window.canvas.map_data["camadas"][0]["dados"][0][0]
    assert grass_tile_id >= AUTOTILE_ID_BASE

    # Seleciona camada 1 via clique real na barra de 7 ícones do LayerPanel e pinta tile fixo 25
    qtbot.mouseClick(window.layer_panel.layer_buttons[1], Qt.MouseButton.LeftButton)
    assert window.canvas.active_layer == 1

    palette_cols = window.tileset_palette.display_cols
    slot_25 = window.tileset_palette.autotile_count + 25
    chest_col, chest_row = slot_25 % palette_cols, slot_25 // palette_cols
    qtbot.mouseClick(
        window.tileset_palette.grid,
        Qt.MouseButton.LeftButton,
        pos=_cell_center(ts, chest_col, chest_row),
    )
    assert window.tileset_palette.selected_tile_id == 25
    assert window.canvas.autotile_enabled is False
    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 0, 0))
    assert window.canvas.map_data["camadas"][0]["dados"][0][0] == grass_tile_id
    assert window.canvas.map_data["camadas"][1]["dados"][0][0] == 25

    grass_pm = window.canvas.tileset_cache.get_tile_pixmap(grass_tile_id)
    chest_pm = window.canvas.tileset_cache.get_tile_pixmap(25)
    assert grass_pm is not None and chest_pm is not None
    grass_img = grass_pm.toImage()
    chest_img = chest_pm.toImage()
    assert chest_img.pixelColor(6, 6).alpha() == 0
    assert grass_img.pixelColor(6, 6).alpha() == 255
    assert chest_img.pixelColor(15, 18).alpha() == 255

    canvas_img = window.canvas.grab().toImage()
    # Região transparente do tile superior mostra exatamente a grama da camada inferior
    assert canvas_img.pixelColor(6, 6) == grass_img.pixelColor(6, 6)
    # Centro opaco do tile superior mostra o objeto sobreposto
    assert canvas_img.pixelColor(15, 18) == chest_img.pixelColor(15, 18)

    minimap_img = window.minimap.grab().toImage()
    mm_cell_w = max(1, minimap_img.width() // mapa["largura"])
    mm_cell_h = max(1, minimap_img.height() // mapa["altura"])
    mm_bg = minimap_img.pixelColor(minimap_img.width() - 4, minimap_img.height() - 4)
    assert minimap_img.pixelColor(mm_cell_w // 2, mm_cell_h // 2) != mm_bg

    # 5) Sincronização entre canvas, minimap, layer_panel, event_inspector e troca de autotile_path
    assert window.minimap.map_data is window.canvas.map_data
    assert window.minimap.tileset_cache is window.canvas.tileset_cache
    assert window.layer_panel.layer_list.count() == 5
    assert window.layer_panel.current_layer_index() == window.canvas.active_layer
    assert window.event_inspector.pos_x_spin.maximum() == mapa["largura"] - 1
    assert window.event_inspector.pos_y_spin.maximum() == mapa["altura"] - 1

    # Novo submapa herda 32x32 e configure_map com autotile_path ausente entra em fallback seguro
    sub = window.create_new_map(parent_id=window.active_map_id, nome="Submapa 32")
    assert sub["tamanho_tile"] == DEFAULT_TILE_SIZE
    assert window.canvas.tile_size == DEFAULT_TILE_SIZE
    assert window.tileset_palette.is_autotile_fallback is False
    assert window.minimap.map_data is window.canvas.map_data

    window.configure_map(
        map_id=sub["id"],
        nome="Submapa Fallback",
        largura=8,
        altura=7,
        autotile_path=str(tmp_path / "autotile_ausente.png"),
    )
    assert window.tileset_palette.is_autotile_fallback is True
    assert window.canvas.tileset_cache.autotile_cache.is_fallback is True
    assert window.minimap.map_data is window.canvas.map_data
    assert window.event_inspector.pos_x_spin.maximum() == 7
    assert window.event_inspector.pos_y_spin.maximum() == 6

    # Voltar ao mapa original restaura o autotile padrão sem fallback
    window.switch_active_map("auto_ui")
    assert window.tileset_palette.is_autotile_fallback is False
    assert window.canvas.tileset_cache.autotile_cache.is_fallback is False
    assert window.minimap.map_data is window.canvas.map_data
    assert window.layer_panel.layer_list.count() == 5
    assert window.event_inspector.pos_x_spin.maximum() == mapa["largura"] - 1
    assert window.event_inspector.pos_y_spin.maximum() == mapa["altura"] - 1

