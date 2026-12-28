"""Testes unitários para o gerador de assets padrão 32x32 RGBA."""

from __future__ import annotations

import struct
import zlib
from pathlib import Path

from core.autotile import AUTOTILE_BLOCK_ROWS, AUTOTILE_COLS
from scripts.generate_default_tileset import (
    AUTOTILE_TERRAIN_COUNT,
    TILE_SIZE,
    generate_default_autotile,
    generate_default_tileset,
)


def _read_png_info(png_path: Path) -> tuple[int, int, int, int, bytes]:
    """Lê largura, altura, bit_depth, color_type e pixels RGBA descomprimidos de um PNG."""
    data = png_path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"

    pos = 8
    width = height = bit_depth = color_type = 0
    idat_chunks: list[bytes] = []

    while pos < len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        chunk_type = data[pos + 4 : pos + 8]
        chunk_data = data[pos + 8 : pos + 8 + length]
        pos += 12 + length

        if chunk_type == b"IHDR":
            width, height, bit_depth, color_type = struct.unpack(">IIBB", chunk_data[:10])
        elif chunk_type == b"IDAT":
            idat_chunks.append(chunk_data)
        elif chunk_type == b"IEND":
            break

    raw = zlib.decompress(b"".join(idat_chunks))
    return width, height, bit_depth, color_type, raw


def _has_transparent_pixel(width: int, height: int, raw: bytes) -> bool:
    """Retorna True se houver pelo menos um pixel com alpha == 0 no buffer RGBA."""
    stride = width * 4 + 1
    for y in range(height):
        row_start = y * stride + 1
        for x in range(width):
            if raw[row_start + x * 4 + 3] == 0:
                return True
    return False


def test_generate_default_autotile_dimensions_rgba_and_terrains(tmp_path: Path) -> None:
    """WHEN generate_default_autotile() é executado
    THEN gera PNG RGBA 32x32 com >= 10 terrenos verticais e transparência real.
    """
    out = generate_default_autotile(tmp_path / "autotile_padrao.png")
    assert out.exists()

    width, height, bit_depth, color_type, raw = _read_png_info(out)
    assert width == AUTOTILE_COLS * TILE_SIZE
    assert height % (AUTOTILE_BLOCK_ROWS * TILE_SIZE) == 0
    terrain_count = height // (AUTOTILE_BLOCK_ROWS * TILE_SIZE)
    assert terrain_count >= 10
    assert terrain_count == AUTOTILE_TERRAIN_COUNT
    assert bit_depth == 8
    assert color_type == 6  # RGBA
    assert _has_transparent_pixel(width, height, raw)


def test_generate_default_tileset_dimensions_rgba_and_transparency(tmp_path: Path) -> None:
    """WHEN generate_default_tileset() é executado
    THEN gera PNG RGBA 32x32 com transparência real nos objetos únicos.
    """
    out = generate_default_tileset(tmp_path / "tileset_padrao.png")
    assert out.exists()

    width, height, bit_depth, color_type, raw = _read_png_info(out)
    assert width > 0 and width % TILE_SIZE == 0
    assert height > 0 and height % TILE_SIZE == 0
    assert bit_depth == 8
    assert color_type == 6  # RGBA
    assert _has_transparent_pixel(width, height, raw)


def test_committed_default_assets_match_32x32_rgba_spec() -> None:
    """Assets padrão em assets/tilesets/ respeitam dimensões 32x32, RGBA e >= 10 terrenos."""
    autotile_path = Path("assets") / "tilesets" / "autotile_padrao.png"
    tileset_path = Path("assets") / "tilesets" / "tileset_padrao.png"

    assert autotile_path.exists()
    assert tileset_path.exists()

    aw, ah, abd, act, araw = _read_png_info(autotile_path)
    assert aw == AUTOTILE_COLS * TILE_SIZE
    assert ah % (AUTOTILE_BLOCK_ROWS * TILE_SIZE) == 0
    assert (ah // (AUTOTILE_BLOCK_ROWS * TILE_SIZE)) >= 10
    assert abd == 8 and act == 6
    assert _has_transparent_pixel(aw, ah, araw)

    tw, th, tbd, tct, traw = _read_png_info(tileset_path)
    assert tw > 0 and tw % TILE_SIZE == 0
    assert th > 0 and th % TILE_SIZE == 0
    assert tbd == 8 and tct == 6
    assert _has_transparent_pixel(tw, th, traw)
