"""Testes de interface (pytest-qt) para a paleta PNG vertical e fallback seguro."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QPoint, Qt

from core.autotile import (
    AUTOTILE_ID_BASE,
    BIT_EAST,
    BIT_NORTH,
    BIT_SOUTH,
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
    palette = TilesetPalette(tile_size=64, tileset_path=png_path)
    qtbot.addWidget(palette)

    assert palette.is_fallback is False
    assert palette.cache.spec is not None
    assert palette.cache.spec.total_tiles == 32

    selected: list[int] = []
    palette.tile_selected.connect(selected.append)
    palette.select_tile(5)

    assert palette.selected_tile_id == 5
    assert selected == [5]


def test_tileset_palette_fallback_sem_arquivo(qtbot, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
    missing = tmp_path / "inexistente.png"
    palette = TilesetPalette(tile_size=64, tileset_path=missing)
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
    # Clica com mouse real no tile (col=3, row=1 -> tile_id = 1 * 8 + 3 = 11) na paleta
    qtbot.mouseClick(
        window.tileset_palette.grid,
        Qt.MouseButton.LeftButton,
        pos=QPoint(3 * ts + ts // 2, 1 * ts + ts // 2),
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
    assert window.autotile_palette.isVisible() is False
    assert window.collision_palette.isVisible() is False
    assert window.autotile_palette.is_fallback is False
    assert window.canvas.tileset_cache.autotile_cache.is_fallback is False
    assert window.autotile_palette.cache.terrain_count >= 4

    # Ativar Autotile exibe a AutotilePalette integrada na barra esquerda com rolagem vertical
    window.autotile_action.trigger()
    qtbot.wait(20)
    assert window.canvas.autotile_enabled is True
    assert window.autotile_palette.isVisible() is True
    assert window.tileset_palette.isVisible() is False
    assert window.collision_palette.isVisible() is False
    assert window.autotile_palette.verticalScrollBar().maximum() > 0

    # Modo Editar Colisão sobrepõe a AutotilePalette e restaura ao sair
    window.collision_mode_action.trigger()
    qtbot.wait(20)
    assert window.collision_palette.isVisible() is True
    assert window.autotile_palette.isVisible() is False
    assert window.tileset_palette.isVisible() is False

    window.collision_mode_action.trigger()
    qtbot.wait(20)
    assert window.collision_palette.isVisible() is False
    assert window.autotile_palette.isVisible() is True
    assert window.tileset_palette.isVisible() is False

    # Verifica transparência RGBA preservada na variante isolada
    iso_pm = window.canvas.tileset_cache.get_tile_pixmap(make_autotile_id(0, 0))
    assert iso_pm is not None
    assert iso_pm.toImage().pixelColor(0, 0).alpha() == 0

    ts = window.canvas.tile_size

    # 1) Clique simples com terreno 0 (bloco superior, row=0) na AutotilePalette real
    qtbot.mouseClick(
        window.autotile_palette.grid,
        Qt.MouseButton.LeftButton,
        pos=_cell_center(ts, 0, 0),
    )
    assert window.autotile_palette.selected_tile_id >= AUTOTILE_ID_BASE
    assert window.autotile_palette.selected_tile_id == make_autotile_id(0, 0)
    assert window.canvas.active_tile_id == make_autotile_id(0, 0)

    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 1, 1))
    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 1, 2))

    # 2) Arraste contínuo com terreno 1 (bloco 1, row=4) encostando no terreno 0
    qtbot.mouseClick(
        window.autotile_palette.grid,
        Qt.MouseButton.LeftButton,
        pos=_cell_center(ts, 0, 4),
    )
    assert window.autotile_palette.selected_tile_id == make_autotile_id(1, 0)
    assert window.canvas.active_tile_id == make_autotile_id(1, 0)

    qtbot.mousePress(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 2, 1))
    qtbot.mouseMove(window.canvas, pos=_cell_center(ts, 2, 2))
    qtbot.mouseRelease(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 2, 2))

    layer0 = window.canvas.map_data["camadas"][0]["dados"]
    assert get_autotile_mask(layer0[1][1]) == BIT_SOUTH
    assert get_autotile_mask(layer0[2][1]) == BIT_NORTH
    assert get_autotile_mask(layer0[1][2]) == BIT_SOUTH
    assert get_autotile_mask(layer0[2][2]) == BIT_NORTH

    # 3) Ferramenta Retângulo com terreno 2 (bloco 2, row=8) encostando no terreno 1
    window.tool_actions["rectangle"].trigger()
    assert window.canvas.tool == "rectangle"
    qtbot.mouseClick(
        window.autotile_palette.grid,
        Qt.MouseButton.LeftButton,
        pos=_cell_center(ts, 0, 8),
    )
    assert window.autotile_palette.selected_tile_id == make_autotile_id(2, 0)
    assert window.canvas.active_tile_id == make_autotile_id(2, 0)

    qtbot.mousePress(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 3, 1))
    qtbot.mouseMove(window.canvas, pos=_cell_center(ts, 4, 2))
    qtbot.mouseRelease(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 4, 2))

    # Retângulo 2x2 de terreno 2 forma bordas internas perfeitas sem puxar terreno 1 à esquerda
    assert layer0[1][3] == make_autotile_id(2, BIT_EAST | BIT_SOUTH)
    assert layer0[1][4] == make_autotile_id(2, BIT_WEST | BIT_SOUTH)
    assert layer0[2][3] == make_autotile_id(2, BIT_NORTH | BIT_EAST)
    assert layer0[2][4] == make_autotile_id(2, BIT_NORTH | BIT_WEST)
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

    # 4) Renderização RGBA de camada superior (baú/sobreposição linha 3) sobre camada inferior
    window.autotile_action.trigger()
    window.tool_actions["pencil"].trigger()
    qtbot.wait(20)
    assert window.tileset_palette.isVisible() is True
    assert window.autotile_palette.isVisible() is False

    # Pinta piso de grama (tile_id=0) na camada 0 em (0, 0)
    qtbot.mouseClick(
        window.tileset_palette.grid,
        Qt.MouseButton.LeftButton,
        pos=_cell_center(ts, 0, 0),
    )
    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 0, 0))

    # Seleciona camada 1 via clique real no LayerPanel e pinta tile RGBA (col=1, row=3 -> id=25)
    layer1_rect = window.layer_panel.layer_list.visualItemRect(
        window.layer_panel.layer_list.item(1)
    )
    qtbot.mouseClick(
        window.layer_panel.layer_list.viewport(),
        Qt.MouseButton.LeftButton,
        pos=layer1_rect.center(),
    )
    assert window.canvas.active_layer == 1

    qtbot.mouseClick(
        window.tileset_palette.grid,
        Qt.MouseButton.LeftButton,
        pos=_cell_center(ts, 1, 3),
    )
    assert window.tileset_palette.selected_tile_id == 25
    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=_cell_center(ts, 0, 0))
    assert window.canvas.map_data["camadas"][0]["dados"][0][0] == 0
    assert window.canvas.map_data["camadas"][1]["dados"][0][0] == 25

    grass_pm = window.canvas.tileset_cache.get_tile_pixmap(0)
    chest_pm = window.canvas.tileset_cache.get_tile_pixmap(25)
    assert grass_pm is not None and chest_pm is not None
    grass_img = grass_pm.toImage()
    chest_img = chest_pm.toImage()
    assert chest_img.pixelColor(3, 3).alpha() == 0
    assert chest_img.pixelColor(30, 36).alpha() == 255

    canvas_img = window.canvas.grab().toImage()
    # Canto transparente do tile superior mostra exatamente a grama da camada inferior
    assert canvas_img.pixelColor(3, 3) == grass_img.pixelColor(3, 3)
    # Centro opaco do tile superior mostra o baú sobreposto
    assert canvas_img.pixelColor(30, 36) == chest_img.pixelColor(30, 36)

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

    # Novo submapa herda 64x64 e configure_map com autotile_path ausente entra em fallback seguro
    sub = window.create_new_map(parent_id=window.active_map_id, nome="Submapa 64")
    assert sub["tamanho_tile"] == DEFAULT_TILE_SIZE
    assert window.canvas.tile_size == DEFAULT_TILE_SIZE
    assert window.autotile_palette.is_fallback is False
    assert window.minimap.map_data is window.canvas.map_data

    window.configure_map(
        map_id=sub["id"],
        nome="Submapa Fallback",
        largura=8,
        altura=7,
        autotile_path=str(tmp_path / "autotile_ausente.png"),
    )
    assert window.autotile_palette.is_fallback is True
    assert window.canvas.tileset_cache.autotile_cache.is_fallback is True
    assert window.minimap.map_data is window.canvas.map_data
    assert window.event_inspector.pos_x_spin.maximum() == 7
    assert window.event_inspector.pos_y_spin.maximum() == 6

    # Voltar ao mapa original restaura o autotile padrão sem fallback
    window.switch_active_map("auto_ui")
    assert window.autotile_palette.is_fallback is False
    assert window.canvas.tileset_cache.autotile_cache.is_fallback is False
    assert window.minimap.map_data is window.canvas.map_data
    assert window.layer_panel.layer_list.count() == 5
    assert window.event_inspector.pos_x_spin.maximum() == mapa["largura"] - 1
    assert window.event_inspector.pos_y_spin.maximum() == mapa["altura"] - 1

