"""Testes unitários para core/tileset.py."""

from __future__ import annotations

from pathlib import Path

import pytest

from core.tileset import (
    DEFAULT_AUTOTILE_PATH,
    DEFAULT_TILESET_ID,
    get_tile_rect,
    resolve_map_autotile_path,
    resolve_map_tileset_path,
    resolve_tileset_path,
    validate_tileset_dimensions,
)


def test_validate_tileset_dimensions_valido() -> None:
    spec = validate_tileset_dimensions(256, 128, 32)
    assert spec.cols == 8
    assert spec.rows == 4
    assert spec.total_tiles == 32


@pytest.mark.parametrize(
    ("width", "height", "tile_size"),
    [
        (250, 128, 32),
        (256, 100, 32),
        (0, 64, 32),
        (64, -32, 32),
        (64, 64, 0),
    ],
)
def test_validate_tileset_dimensions_invalido(width: int, height: int, tile_size: int) -> None:
    with pytest.raises(ValueError):
        validate_tileset_dimensions(width, height, tile_size)


def test_get_tile_rect_calcula_indice_correto() -> None:
    spec = validate_tileset_dimensions(256, 128, 32)
    rect0 = get_tile_rect(0, spec)
    assert (rect0.x, rect0.y, rect0.width, rect0.height) == (0, 0, 32, 32)

    rect9 = get_tile_rect(9, spec)  # col = 1, row = 1
    assert (rect9.x, rect9.y, rect9.width, rect9.height) == (32, 32, 32, 32)


def test_get_tile_rect_fora_do_intervalo() -> None:
    spec = validate_tileset_dimensions(64, 64, 32)
    with pytest.raises(ValueError):
        get_tile_rect(-1, spec)
    with pytest.raises(ValueError):
        get_tile_rect(4, spec)


def test_resolve_tileset_path_padrao_e_customizado(tmp_path: Path) -> None:
    assert resolve_tileset_path(None) == Path("assets") / "tilesets" / f"{DEFAULT_TILESET_ID}.png"
    assert resolve_tileset_path("mapa_vila", base_dir=tmp_path) == tmp_path / "mapa_vila.png"
    assert resolve_tileset_path("mapa_vila.png", base_dir=tmp_path) == tmp_path / "mapa_vila.png"


def test_resolve_map_tileset_and_autotile_paths_relative_and_absolute(tmp_path: Path) -> None:
    local_ts = tmp_path / "custom_ts.png"
    local_ts.write_bytes(b"png")
    local_at = tmp_path / "custom_at.png"
    local_at.write_bytes(b"png")

    # Caminho relativo resolvido via map_dir
    map_rel = {
        "tileset_id": DEFAULT_TILESET_ID,
        "tileset_path": "custom_ts.png",
        "autotile_path": "custom_at.png",
    }
    assert resolve_map_tileset_path(map_rel, map_dir=tmp_path) == local_ts
    assert resolve_map_autotile_path(map_rel, map_dir=tmp_path) == local_at

    # Caminho absoluto preservado
    map_abs = {
        "tileset_id": DEFAULT_TILESET_ID,
        "tileset_path": str(local_ts),
        "autotile_path": str(local_at),
    }
    assert resolve_map_tileset_path(map_abs) == local_ts
    assert resolve_map_autotile_path(map_abs) == local_at

    # Fallback para padrão quando ausentes
    map_default = {"tileset_id": DEFAULT_TILESET_ID}
    assert resolve_map_tileset_path(map_default) == (
        Path("assets") / "tilesets" / f"{DEFAULT_TILESET_ID}.png"
    )
    assert resolve_map_autotile_path(map_default) == DEFAULT_AUTOTILE_PATH
