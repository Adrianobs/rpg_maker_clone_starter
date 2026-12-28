"""Testes unitários para o gerador de assets padrão 32x32 RGBA."""

from __future__ import annotations

import hashlib
import math
import struct
import subprocess
import sys
import zlib
from pathlib import Path

from core.autotile import (
    AUTOTILE_BLOCK_ROWS,
    AUTOTILE_COLS,
    VARIANT_TO_MASK,
    get_autotile_cell_coords,
)
from scripts.generate_default_tileset import (
    AUTOTILE_TERRAIN_COUNT,
    COLS,
    DEFAULT_AUTOTILE_SPECS,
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


def _cell_has_transparent_pixel(width: int, raw: bytes, col: int, row: int) -> bool:
    """Retorna True se houver qualquer pixel alpha == 0 na célula 32x32 (col, row)."""
    stride = width * 4 + 1
    y0 = row * TILE_SIZE
    x0 = col * TILE_SIZE
    for y in range(y0, y0 + TILE_SIZE):
        row_start = y * stride + 1
        for x in range(x0, x0 + TILE_SIZE):
            if raw[row_start + x * 4 + 3] == 0:
                return True
    return False


def _hash_tile_cell(width: int, raw: bytes, col: int, row: int) -> str:
    """Calcula hash SHA-256 dos pixels RGBA de uma célula 32x32."""
    stride = width * 4 + 1
    h = hashlib.sha256()
    y0 = row * TILE_SIZE
    x0 = col * TILE_SIZE * 4
    for y in range(y0, y0 + TILE_SIZE):
        row_start = y * stride + 1 + x0
        h.update(raw[row_start : row_start + TILE_SIZE * 4])
    return h.hexdigest()


def _hash_autotile_block(width: int, raw: bytes, block_idx: int) -> str:
    """Calcula hash SHA-256 de um bloco vertical completo de autotile."""
    block_h = AUTOTILE_BLOCK_ROWS * TILE_SIZE
    stride = width * 4 + 1
    y0 = block_idx * block_h
    h = hashlib.sha256()
    for y in range(y0, y0 + block_h):
        row_start = y * stride + 1
        h.update(raw[row_start : row_start + width * 4])
    return h.hexdigest()


def test_default_autotile_base_terrains_opaque_and_overlays_transparent(
    tmp_path: Path,
) -> None:
    """WHEN generate_default_autotile() é executado
    THEN terrenos base não têm alpha == 0 nas bordas, sobreposições preservam alpha == 0
    e a folha contém >= 12 blocos cobrindo todas as categorias estruturais.
    """
    out = generate_default_autotile(tmp_path / "autotile_padrao.png")
    width, height, bit_depth, color_type, raw = _read_png_info(out)
    assert bit_depth == 8 and color_type == 6

    block_h = AUTOTILE_BLOCK_ROWS * TILE_SIZE
    terrain_count = height // block_h
    assert terrain_count >= 12

    kinds = {spec.kind for spec in DEFAULT_AUTOTILE_SPECS}
    assert {"terrain", "wall", "roof", "fence", "rail", "vegetation"}.issubset(kinds)

    for idx, spec in enumerate(DEFAULT_AUTOTILE_SPECS):
        variant_has_alpha = [
            _cell_has_transparent_pixel(width, raw, *get_autotile_cell_coords(idx, mask))
            for mask in VARIANT_TO_MASK.values()
        ]
        if spec.kind in ("terrain", "wall"):
            assert not any(
                variant_has_alpha
            ), f"Terreno base {spec.name} não deve ter alpha == 0 em nenhuma variante"
        else:
            assert any(
                variant_has_alpha
            ), f"Sobreposição {spec.name} deve preservar alpha == 0"


def test_cli_generates_small_and_medium_volumes_deterministically(tmp_path: Path) -> None:
    """WHEN o script é executado via CLI com --tiles e --autotiles (10, 15, 64)
    THEN gera PNGs 32x32 RGBA válidos com dimensões exatas e determinismo por --seed.
    """
    script = Path("scripts") / "generate_default_tileset.py"
    for tiles, autotiles in ((10, 10), (15, 15), (64, 64)):
        out_dir = tmp_path / f"v_{tiles}_{autotiles}"
        result = subprocess.run(
            [
                sys.executable,
                str(script),
                "--tiles",
                str(tiles),
                "--autotiles",
                str(autotiles),
                "--seed",
                "123",
                "--output-dir",
                str(out_dir),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, result.stderr

        ts_path = out_dir / "tileset_padrao.png"
        at_path = out_dir / "autotile_padrao.png"
        assert ts_path.exists() and at_path.exists()

        tw, th, tbd, tct, traw = _read_png_info(ts_path)
        assert tw == COLS * TILE_SIZE
        assert th == math.ceil(tiles / COLS) * TILE_SIZE
        assert tbd == 8 and tct == 6
        assert _has_transparent_pixel(tw, th, traw)

        aw, ah, abd, act, _ = _read_png_info(at_path)
        assert aw == AUTOTILE_COLS * TILE_SIZE
        assert ah == autotiles * AUTOTILE_BLOCK_ROWS * TILE_SIZE
        assert abd == 8 and act == 6

    # Determinismo por --seed
    dir_a = tmp_path / "seed_a"
    dir_b = tmp_path / "seed_b"
    dir_c = tmp_path / "seed_c"
    for out_dir, seed in ((dir_a, "777"), (dir_b, "777"), (dir_c, "888")):
        res = subprocess.run(
            [
                sys.executable,
                str(script),
                "--tiles",
                "15",
                "--autotiles",
                "15",
                "--seed",
                seed,
                "--output-dir",
                str(out_dir),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert res.returncode == 0, res.stderr

    assert (dir_a / "tileset_padrao.png").read_bytes() == (
        dir_b / "tileset_padrao.png"
    ).read_bytes()
    assert (dir_a / "autotile_padrao.png").read_bytes() == (
        dir_b / "autotile_padrao.png"
    ).read_bytes()
    assert (dir_a / "tileset_padrao.png").read_bytes() != (
        dir_c / "tileset_padrao.png"
    ).read_bytes()
    assert (dir_a / "autotile_padrao.png").read_bytes() != (
        dir_c / "autotile_padrao.png"
    ).read_bytes()


def test_high_visual_variety_distinct_hashes_for_large_volumes(tmp_path: Path) -> None:
    """WHEN o gerador cria 64 tiles fixos e 64 autotiles
    THEN todos os tiles fixos e blocos de autotile possuem hashes de pixels distintos.
    """
    count = 64
    ts_path = generate_default_tileset(
        tmp_path / "tileset_64.png", tile_count=count, seed=99
    )
    at_path = generate_default_autotile(
        tmp_path / "autotile_64.png", autotile_count=count, seed=99
    )

    tw, _, _, _, traw = _read_png_info(ts_path)
    tile_hashes = {
        _hash_tile_cell(tw, traw, idx % COLS, idx // COLS) for idx in range(count)
    }
    assert len(tile_hashes) == count

    aw, _, _, _, araw = _read_png_info(at_path)
    autotile_hashes = {_hash_autotile_block(aw, araw, idx) for idx in range(count)}
    assert len(autotile_hashes) == count
