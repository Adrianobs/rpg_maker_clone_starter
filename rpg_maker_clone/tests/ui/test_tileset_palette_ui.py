"""Testes de interface (pytest-qt) para a paleta PNG vertical e fallback seguro."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QPoint, Qt

from core.map_data import create_map
from editor.main_window import EditorMainWindow
from editor.tileset_palette import TilesetPalette


def test_tileset_palette_carrega_png_e_seleciona_tile(qtbot) -> None:  # type: ignore[no-untyped-def]
    png_path = Path("assets") / "tilesets" / "tileset_padrao.png"
    palette = TilesetPalette(tile_size=32, tileset_path=png_path)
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
    palette = TilesetPalette(tile_size=32, tileset_path=missing)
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
