"""Testes de interface (pytest-qt) para a paleta PNG vertical e fallback seguro."""

from __future__ import annotations

from pathlib import Path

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
