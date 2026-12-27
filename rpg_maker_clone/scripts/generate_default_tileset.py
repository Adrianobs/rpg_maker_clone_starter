"""Gera o tileset PNG padrão ``assets/tilesets/tileset_padrao.png`` (8x4 tiles de 32x32)."""

from __future__ import annotations

import struct
import zlib
from pathlib import Path

TILE_SIZE = 32
COLS = 8
ROWS = 4
WIDTH = COLS * TILE_SIZE
HEIGHT = ROWS * TILE_SIZE

Color = tuple[int, int, int, int]


def _make_png(width: int, height: int, pixels: bytearray) -> bytes:
    """Codifica um buffer RGBA bruto em bytes PNG válidos."""

    def chunk(chunk_type: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)

    raw_rows = bytearray()
    stride = width * 4
    for y in range(height):
        raw_rows.append(0)  # filtro None
        start = y * stride
        raw_rows.extend(pixels[start : start + stride])

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(raw_rows), level=9)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


def _set_px(pixels: bytearray, x: int, y: int, color: Color) -> None:
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        idx = (y * WIDTH + x) * 4
        pixels[idx : idx + 4] = bytes(color)


def _fill_tile(pixels: bytearray, col: int, row: int, color: Color) -> None:
    ox, oy = col * TILE_SIZE, row * TILE_SIZE
    for y in range(TILE_SIZE):
        for x in range(TILE_SIZE):
            _set_px(pixels, ox + x, oy + y, color)


def _draw_rect(
    pixels: bytearray,
    col: int,
    row: int,
    x0: int,
    y0: int,
    w: int,
    h: int,
    color: Color,
) -> None:
    ox, oy = col * TILE_SIZE, row * TILE_SIZE
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            _set_px(pixels, ox + x, oy + y, color)


def _draw_grass(pixels: bytearray, col: int, row: int) -> None:
    _fill_tile(pixels, col, row, (68, 148, 72, 255))
    for i in range(6):
        gx = (i * 5 + 3) % (TILE_SIZE - 4)
        gy = (i * 9 + 4) % (TILE_SIZE - 6)
        _draw_rect(pixels, col, row, gx, gy, 2, 4, (98, 182, 92, 255))
        _draw_rect(pixels, col, row, gx + 1, gy + 2, 2, 3, (52, 120, 56, 255))


def _draw_water(pixels: bytearray, col: int, row: int) -> None:
    _fill_tile(pixels, col, row, (42, 112, 188, 255))
    for y in (6, 16, 25):
        _draw_rect(pixels, col, row, 4, y, 10, 2, (96, 168, 232, 255))
        _draw_rect(pixels, col, row, 18, y + 3, 9, 2, (74, 146, 214, 255))


def _draw_wall(pixels: bytearray, col: int, row: int) -> None:
    _fill_tile(pixels, col, row, (108, 104, 112, 255))
    for by in range(0, TILE_SIZE, 8):
        _draw_rect(pixels, col, row, 0, by, TILE_SIZE, 1, (64, 60, 68, 255))
        offset = 0 if (by // 8) % 2 == 0 else 8
        for bx in range(offset, TILE_SIZE, 16):
            _draw_rect(pixels, col, row, bx, by, 1, 8, (64, 60, 68, 255))


def _draw_stone(pixels: bytearray, col: int, row: int) -> None:
    _fill_tile(pixels, col, row, (124, 128, 134, 255))
    _draw_rect(pixels, col, row, 3, 4, 11, 9, (152, 156, 162, 255))
    _draw_rect(pixels, col, row, 17, 6, 11, 10, (140, 144, 150, 255))
    _draw_rect(pixels, col, row, 6, 17, 14, 11, (146, 150, 156, 255))
    _draw_rect(pixels, col, row, 22, 19, 8, 9, (102, 106, 112, 255))


def _draw_wood_floor(pixels: bytearray, col: int, row: int) -> None:
    _fill_tile(pixels, col, row, (158, 108, 66, 255))
    for y in range(0, TILE_SIZE, 8):
        _draw_rect(pixels, col, row, 0, y, TILE_SIZE, 1, (112, 72, 42, 255))
        shade = (172, 122, 78, 255) if (y // 8) % 2 == 0 else (146, 98, 58, 255)
        _draw_rect(pixels, col, row, 0, y + 1, TILE_SIZE, 7, shade)
        _draw_rect(pixels, col, row, (y * 3 + 7) % 28, y + 1, 1, 7, (112, 72, 42, 255))


def _draw_tree(pixels: bytearray, col: int, row: int) -> None:
    _draw_grass(pixels, col, row)
    # Tronco
    _draw_rect(pixels, col, row, 12, 20, 8, 10, (110, 70, 42, 255))
    # Copa
    _draw_rect(pixels, col, row, 6, 4, 20, 18, (34, 108, 46, 255))
    _draw_rect(pixels, col, row, 4, 8, 24, 12, (46, 134, 58, 255))
    _draw_rect(pixels, col, row, 8, 6, 16, 10, (68, 164, 72, 255))


def _draw_sand(pixels: bytearray, col: int, row: int) -> None:
    _fill_tile(pixels, col, row, (218, 198, 132, 255))
    for i in range(10):
        px = (i * 7 + 2) % TILE_SIZE
        py = (i * 11 + 5) % TILE_SIZE
        _draw_rect(pixels, col, row, px, py, 2, 2, (196, 174, 108, 255))


def _draw_dirt(pixels: bytearray, col: int, row: int) -> None:
    _fill_tile(pixels, col, row, (132, 92, 58, 255))
    for i in range(8):
        px = (i * 9 + 3) % (TILE_SIZE - 2)
        py = (i * 7 + 2) % (TILE_SIZE - 2)
        _draw_rect(pixels, col, row, px, py, 3, 2, (108, 72, 44, 255))


def generate_default_tileset(output_path: Path | None = None) -> Path:
    """Gera o arquivo PNG padrão e retorna o caminho gravado."""
    target = (
        Path(output_path)
        if output_path is not None
        else Path("assets") / "tilesets" / "tileset_padrao.png"
    )
    target.parent.mkdir(parents=True, exist_ok=True)

    pixels = bytearray(WIDTH * HEIGHT * 4)

    # Linha 0: tiles principais reconhecíveis
    _draw_grass(pixels, 0, 0)
    _draw_water(pixels, 1, 0)
    _draw_wall(pixels, 2, 0)
    _draw_stone(pixels, 3, 0)
    _draw_wood_floor(pixels, 4, 0)
    _draw_tree(pixels, 5, 0)
    _draw_sand(pixels, 6, 0)
    _draw_dirt(pixels, 7, 0)

    # Linhas 1..3: variações cromáticas simples para demonstrar altura dinâmica
    palette = [
        (56, 136, 68, 255),
        (58, 128, 198, 255),
        (138, 76, 64, 255),
        (164, 168, 176, 255),
        (182, 134, 88, 255),
        (220, 188, 68, 255),
        (114, 92, 148, 255),
        (84, 92, 102, 255),
    ]
    for row in range(1, ROWS):
        for col in range(COLS):
            r, g, b, a = palette[(col + row * 2) % len(palette)]
            _fill_tile(pixels, col, row, (r, g, b, a))
            _draw_rect(
                pixels,
                col,
                row,
                0,
                0,
                TILE_SIZE,
                2,
                (min(255, r + 24), min(255, g + 24), min(255, b + 24), a),
            )
            _draw_rect(
                pixels,
                col,
                row,
                0,
                TILE_SIZE - 2,
                TILE_SIZE,
                2,
                (max(0, r - 24), max(0, g - 24), max(0, b - 24), a),
            )

    target.write_bytes(_make_png(WIDTH, HEIGHT, pixels))
    return target


if __name__ == "__main__":
    path = generate_default_tileset()
    print(f"Tileset gerado: {path} ({WIDTH}x{HEIGHT}px, {COLS}x{ROWS} tiles de {TILE_SIZE}px)")
