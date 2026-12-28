"""Gera os PNGs RGBA 64x64 padrão: tileset_padrao.png e autotile_padrao.png."""

from __future__ import annotations

import struct
import zlib
from pathlib import Path

TILE_SIZE = 64
COLS = 8
ROWS = 4
WIDTH = COLS * TILE_SIZE
HEIGHT = ROWS * TILE_SIZE

AUTOTILE_COLS = 4
AUTOTILE_BLOCK_ROWS = 4
AUTOTILE_TERRAIN_COUNT = 4
AUTOTILE_WIDTH = AUTOTILE_COLS * TILE_SIZE
AUTOTILE_HEIGHT = AUTOTILE_TERRAIN_COUNT * AUTOTILE_BLOCK_ROWS * TILE_SIZE

BIT_NORTH = 1
BIT_EAST = 2
BIT_SOUTH = 4
BIT_WEST = 8

Color = tuple[int, int, int, int]
TRANSPARENT: Color = (0, 0, 0, 0)


def _make_png(width: int, height: int, pixels: bytearray) -> bytes:
    """Codifica um buffer RGBA bruto em bytes PNG válidos."""

    def chunk(chunk_type: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)

    raw_rows = bytearray()
    stride = width * 4
    for y in range(height):
        raw_rows.append(0)
        start = y * stride
        raw_rows.extend(pixels[start : start + stride])

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(raw_rows), level=9)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


def _set_px(pixels: bytearray, buf_w: int, buf_h: int, x: int, y: int, color: Color) -> None:
    if 0 <= x < buf_w and 0 <= y < buf_h:
        idx = (y * buf_w + x) * 4
        pixels[idx : idx + 4] = bytes(color)


def _fill_tile(
    pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int, color: Color
) -> None:
    ox, oy = col * TILE_SIZE, row * TILE_SIZE
    for y in range(TILE_SIZE):
        for x in range(TILE_SIZE):
            _set_px(pixels, buf_w, buf_h, ox + x, oy + y, color)


def _draw_rect(
    pixels: bytearray,
    buf_w: int,
    buf_h: int,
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
            _set_px(pixels, buf_w, buf_h, ox + x, oy + y, color)


def _draw_grass(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    _fill_tile(pixels, buf_w, buf_h, col, row, (66, 146, 70, 255))
    for i in range(18):
        gx = (i * 11 + 5) % (TILE_SIZE - 8)
        gy = (i * 17 + 7) % (TILE_SIZE - 10)
        _draw_rect(pixels, buf_w, buf_h, col, row, gx, gy, 4, 8, (96, 182, 92, 255))
        _draw_rect(pixels, buf_w, buf_h, col, row, gx + 2, gy + 4, 4, 5, (50, 118, 54, 255))


def _draw_water(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    _fill_tile(pixels, buf_w, buf_h, col, row, (38, 108, 186, 255))
    for y in (10, 26, 42, 54):
        _draw_rect(pixels, buf_w, buf_h, col, row, 6, y, 22, 4, (96, 170, 234, 255))
        _draw_rect(pixels, buf_w, buf_h, col, row, 34, y + 6, 20, 4, (72, 146, 214, 255))


def _draw_wall(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    _fill_tile(pixels, buf_w, buf_h, col, row, (108, 104, 114, 255))
    for by in range(0, TILE_SIZE, 16):
        _draw_rect(pixels, buf_w, buf_h, col, row, 0, by, TILE_SIZE, 2, (58, 54, 64, 255))
        _draw_rect(pixels, buf_w, buf_h, col, row, 0, by + 2, TILE_SIZE, 2, (132, 128, 138, 255))
        offset = 0 if (by // 16) % 2 == 0 else 16
        for bx in range(offset, TILE_SIZE, 32):
            _draw_rect(pixels, buf_w, buf_h, col, row, bx, by, 2, 16, (58, 54, 64, 255))


def _draw_stone(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    _fill_tile(pixels, buf_w, buf_h, col, row, (124, 128, 136, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 6, 8, 22, 18, (152, 156, 164, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 34, 12, 22, 20, (140, 144, 152, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 12, 34, 28, 22, (146, 150, 158, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 44, 38, 16, 18, (100, 104, 112, 255))


def _draw_wood_floor(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    _fill_tile(pixels, buf_w, buf_h, col, row, (158, 108, 66, 255))
    for y in range(0, TILE_SIZE, 16):
        _draw_rect(pixels, buf_w, buf_h, col, row, 0, y, TILE_SIZE, 2, (108, 68, 38, 255))
        shade = (174, 124, 80, 255) if (y // 16) % 2 == 0 else (144, 96, 56, 255)
        _draw_rect(pixels, buf_w, buf_h, col, row, 0, y + 2, TILE_SIZE, 14, shade)
        _draw_rect(
            pixels, buf_w, buf_h, col, row, (y * 5 + 14) % 56, y + 2, 2, 14, (108, 68, 38, 255)
        )


def _draw_tree_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Árvore com fundo transparente RGBA real para sobreposição em camadas superiores."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    # Tronco
    _draw_rect(pixels, buf_w, buf_h, col, row, 24, 38, 16, 22, (104, 66, 38, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 28, 38, 6, 22, (128, 86, 52, 255))
    # Copa sombreada
    _draw_rect(pixels, buf_w, buf_h, col, row, 10, 8, 44, 34, (30, 96, 42, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 6, 16, 52, 22, (44, 128, 56, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 14, 12, 34, 18, (68, 164, 72, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 20, 14, 18, 8, (106, 198, 98, 255))


def _draw_sand(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    _fill_tile(pixels, buf_w, buf_h, col, row, (218, 198, 132, 255))
    for i in range(18):
        px = (i * 13 + 4) % (TILE_SIZE - 4)
        py = (i * 19 + 9) % (TILE_SIZE - 4)
        _draw_rect(pixels, buf_w, buf_h, col, row, px, py, 4, 4, (194, 172, 106, 255))


def _draw_dirt(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    _fill_tile(pixels, buf_w, buf_h, col, row, (132, 92, 58, 255))
    for i in range(16):
        px = (i * 15 + 6) % (TILE_SIZE - 6)
        py = (i * 13 + 4) % (TILE_SIZE - 6)
        _draw_rect(pixels, buf_w, buf_h, col, row, px, py, 6, 4, (106, 70, 42, 255))


def _draw_bush_rgba(
    pixels: bytearray,
    buf_w: int,
    buf_h: int,
    col: int,
    row: int,
    *,
    berries: bool = False,
) -> None:
    """Arbusto com fundo transparente RGBA (com opção de frutos vermelhos)."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 10, 26, 44, 28, (28, 92, 42, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 16, 18, 32, 32, (42, 126, 56, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 6, 32, 52, 20, (36, 112, 48, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 20, 22, 24, 14, (72, 164, 76, 255))
    if berries:
        for bx, by in ((18, 30), (30, 26), (42, 34), (24, 42), (38, 44)):
            _draw_rect(pixels, buf_w, buf_h, col, row, bx, by, 5, 5, (206, 44, 52, 255))
            _draw_rect(pixels, buf_w, buf_h, col, row, bx + 1, by + 1, 2, 2, (244, 128, 124, 255))


def _draw_flowers_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Tufo de flores silvestres com transparência RGBA."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    blossoms = (
        (16, 22, (240, 210, 62, 255)),
        (38, 18, (232, 86, 112, 255)),
        (26, 38, (124, 186, 246, 255)),
        (44, 40, (244, 236, 112, 255)),
    )
    for fx, fy, petal in blossoms:
        _draw_rect(pixels, buf_w, buf_h, col, row, fx + 3, fy + 8, 3, 12, (50, 134, 56, 255))
        _draw_rect(pixels, buf_w, buf_h, col, row, fx, fy + 2, 10, 6, petal)
        _draw_rect(pixels, buf_w, buf_h, col, row, fx + 2, fy, 6, 10, petal)
        _draw_rect(pixels, buf_w, buf_h, col, row, fx + 3, fy + 3, 4, 4, (255, 246, 210, 255))


def _draw_boulder_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Rocha sombreada com transparência RGBA."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 12, 26, 40, 28, (86, 92, 102, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 18, 18, 28, 34, (118, 124, 134, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 22, 22, 16, 12, (158, 164, 174, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 16, 46, 34, 8, (64, 68, 76, 255))


def _draw_pine_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Pinheiro em camadas triangulares com fundo transparente RGBA."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 27, 46, 10, 14, (98, 62, 36, 255))
    for i in range(18):
        half = 4 + i
        _draw_rect(
            pixels, buf_w, buf_h, col, row, 32 - half, 6 + i, half * 2, 1, (32, 98, 52, 255)
        )
    for i in range(18):
        half = 6 + i
        _draw_rect(
            pixels, buf_w, buf_h, col, row, 32 - half, 20 + i, half * 2, 1, (26, 84, 46, 255)
        )
    for i in range(14):
        half = 10 + i
        _draw_rect(
            pixels, buf_w, buf_h, col, row, 32 - half, 34 + i, half * 2, 1, (44, 122, 66, 255)
        )


def _draw_stump_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Toco de árvore com anéis internos e transparência RGBA."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 16, 30, 32, 24, (104, 66, 38, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 12, 46, 40, 8, (82, 50, 28, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 18, 24, 28, 10, (194, 152, 104, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 24, 26, 16, 6, (162, 118, 74, 255))


def _draw_mountain_rgba(
    pixels: bytearray,
    buf_w: int,
    buf_h: int,
    col: int,
    row: int,
    *,
    snow: bool = False,
) -> None:
    """Montanha rochosa (com opção de topo nevado) com transparência RGBA."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    for step in range(44):
        y = 12 + step
        half = 2 + (step * 26) // 44
        left_x = 32 - half
        _draw_rect(pixels, buf_w, buf_h, col, row, left_x, y, half, 1, (118, 112, 118, 255))
        _draw_rect(pixels, buf_w, buf_h, col, row, 32, y, half, 1, (82, 78, 88, 255))
        if snow and step < 16:
            snow_w = max(2, half - 1)
            _draw_rect(
                pixels, buf_w, buf_h, col, row, 32 - snow_w, y, snow_w * 2, 1, (238, 244, 252, 255)
            )


def _draw_fence_rgba(
    pixels: bytearray,
    buf_w: int,
    buf_h: int,
    col: int,
    row: int,
    mode: str,
) -> None:
    """Cercas de madeira (horizontal, vertical, poste/canto) em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    dark = (96, 62, 34, 255)
    light = (156, 108, 62, 255)
    if mode == "h":
        _draw_rect(pixels, buf_w, buf_h, col, row, 0, 22, TILE_SIZE, 8, light)
        _draw_rect(pixels, buf_w, buf_h, col, row, 0, 38, TILE_SIZE, 8, light)
        for px in (10, 44):
            _draw_rect(pixels, buf_w, buf_h, col, row, px, 14, 10, 42, dark)
            _draw_rect(pixels, buf_w, buf_h, col, row, px + 2, 16, 6, 38, light)
    elif mode == "v":
        _draw_rect(pixels, buf_w, buf_h, col, row, 26, 0, 12, TILE_SIZE, dark)
        _draw_rect(pixels, buf_w, buf_h, col, row, 28, 0, 8, TILE_SIZE, light)
        for py in (10, 42):
            _draw_rect(pixels, buf_w, buf_h, col, row, 22, py, 20, 10, dark)
            _draw_rect(pixels, buf_w, buf_h, col, row, 24, py + 2, 16, 6, light)
    else:
        _draw_rect(pixels, buf_w, buf_h, col, row, 26, 22, 38, 8, light)
        _draw_rect(pixels, buf_w, buf_h, col, row, 26, 38, 38, 8, light)
        _draw_rect(pixels, buf_w, buf_h, col, row, 26, 22, 12, 42, dark)
        _draw_rect(pixels, buf_w, buf_h, col, row, 24, 14, 16, 42, dark)
        _draw_rect(pixels, buf_w, buf_h, col, row, 26, 16, 12, 38, light)


def _draw_roof_rgba(
    pixels: bytearray,
    buf_w: int,
    buf_h: int,
    col: int,
    row: int,
    primary: Color,
    highlight: Color,
    shadow: Color,
) -> None:
    """Telhado em duas águas com recortes transparentes nas quinas superiores."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    for step in range(44):
        y = 10 + step
        inset = max(0, 18 - step)
        width = TILE_SIZE - inset * 2
        color = highlight if step % 8 < 2 else (shadow if step % 8 == 7 else primary)
        _draw_rect(pixels, buf_w, buf_h, col, row, inset, y, width, 1, color)
    _draw_rect(pixels, buf_w, buf_h, col, row, 2, 54, TILE_SIZE - 4, 6, shadow)


def _draw_chimney_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Chaminé de tijolos com fumaça sutil em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 28, 6, 10, 8, (220, 224, 232, 160))
    _draw_rect(pixels, buf_w, buf_h, col, row, 24, 12, 14, 8, (210, 214, 224, 185))
    _draw_rect(pixels, buf_w, buf_h, col, row, 18, 22, 28, 6, (92, 56, 52, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 20, 28, 24, 30, (148, 76, 62, 255))
    for by in (36, 46):
        _draw_rect(pixels, buf_w, buf_h, col, row, 20, by, 24, 2, (92, 56, 52, 255))


def _draw_window_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Janela com moldura de madeira e vidro azulado em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 14, 14, 36, 36, (104, 66, 38, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 18, 18, 28, 28, (112, 184, 232, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 20, 20, 10, 10, (176, 224, 252, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 30, 18, 4, 28, (104, 66, 38, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 18, 30, 28, 4, (104, 66, 38, 255))


def _draw_door_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Porta de madeira com ferragens em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 14, 10, 36, 50, (88, 54, 30, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 18, 14, 28, 46, (148, 96, 54, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 30, 14, 2, 46, (88, 54, 30, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 38, 34, 5, 5, (230, 198, 72, 255))


def _draw_signpost_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Placa indicativa de madeira em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 28, 30, 8, 28, (104, 66, 38, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 12, 14, 40, 22, (164, 114, 66, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 16, 18, 32, 3, (96, 62, 34, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 16, 25, 24, 3, (96, 62, 34, 255))


def _draw_chest_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Baú de tesouro com moldura dourada em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 12, 22, 40, 30, (124, 72, 34, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 14, 24, 36, 10, (162, 98, 48, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 12, 34, 40, 4, (226, 190, 62, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 28, 32, 8, 10, (242, 212, 92, 255))


def _draw_barrel_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Barril de madeira com aros metálicos em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 16, 16, 32, 40, (146, 94, 52, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 20, 14, 24, 6, (180, 128, 78, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 16, 26, 32, 4, (84, 90, 100, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 16, 42, 32, 4, (84, 90, 100, 255))


def _draw_crate_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Engradado de madeira em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 12, 16, 40, 40, (166, 118, 66, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 12, 16, 40, 4, (112, 74, 38, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 12, 52, 40, 4, (112, 74, 38, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 12, 16, 4, 40, (112, 74, 38, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 48, 16, 4, 40, (112, 74, 38, 255))
    for i in range(28):
        _draw_rect(pixels, buf_w, buf_h, col, row, 18 + i, 22 + i, 4, 4, (124, 84, 44, 255))


def _draw_lamp_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Poste de lampião com brilho quente em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 22, 8, 20, 20, (255, 226, 118, 110))
    _draw_rect(pixels, buf_w, buf_h, col, row, 26, 12, 12, 12, (255, 232, 126, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 24, 10, 16, 4, (64, 68, 78, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 29, 24, 6, 32, (64, 68, 78, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 22, 52, 20, 6, (52, 56, 66, 255))


def _draw_well_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Poço de pedra com água interna em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 12, 30, 40, 24, (118, 122, 132, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 16, 34, 32, 10, (42, 114, 188, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 14, 12, 4, 24, (104, 66, 38, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 46, 12, 4, 24, (104, 66, 38, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 10, 8, 44, 8, (152, 68, 56, 255))


def _draw_campfire_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Fogueira acesa com lenha e chamas em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 14, 42, 36, 8, (112, 68, 36, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 20, 38, 24, 14, (92, 54, 28, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 20, 22, 24, 20, (236, 102, 34, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 24, 16, 16, 22, (250, 174, 44, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 28, 24, 8, 12, (255, 242, 136, 255))


def _draw_monument_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Marco / obelisco de pedra com detalhes em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 16, 48, 32, 10, (110, 116, 126, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 22, 16, 20, 34, (148, 154, 164, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 26, 10, 12, 8, (176, 182, 192, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 28, 24, 8, 14, (86, 156, 212, 255))


def _draw_autotile_variant(
    pixels: bytearray,
    col: int,
    row: int,
    mask: int,
    base_color: Color,
    border_color: Color,
    detail_color: Color,
) -> None:
    """Desenha uma variante 4x4 com bordas orgânicas e transparência externa RGBA."""
    _fill_tile(pixels, AUTOTILE_WIDTH, AUTOTILE_HEIGHT, col, row, TRANSPARENT)
    pad = 8
    x0 = 0 if (mask & BIT_WEST) else pad
    x1 = TILE_SIZE if (mask & BIT_EAST) else TILE_SIZE - pad
    y0 = 0 if (mask & BIT_NORTH) else pad
    y1 = TILE_SIZE if (mask & BIT_SOUTH) else TILE_SIZE - pad

    for y in range(y0, y1):
        for x in range(x0, x1):
            ox, oy = col * TILE_SIZE + x, row * TILE_SIZE + y
            is_border = (
                (not (mask & BIT_WEST) and x < x0 + 5)
                or (not (mask & BIT_EAST) and x >= x1 - 5)
                or (not (mask & BIT_NORTH) and y < y0 + 5)
                or (not (mask & BIT_SOUTH) and y >= y1 - 5)
            )
            if is_border:
                color = border_color
            elif ((x * 7 + y * 13) % 29) < 3:
                color = detail_color
            else:
                color = base_color
            _set_px(pixels, AUTOTILE_WIDTH, AUTOTILE_HEIGHT, ox, oy, color)


def generate_default_tileset(output_path: Path | None = None) -> Path:
    """Gera o tileset temático 64x64 RGBA padrão (512x256px)."""
    target = (
        Path(output_path)
        if output_path is not None
        else Path("assets") / "tilesets" / "tileset_padrao.png"
    )
    target.parent.mkdir(parents=True, exist_ok=True)

    pixels = bytearray(WIDTH * HEIGHT * 4)

    # Linha 0: pisos base + árvore RGBA
    _draw_grass(pixels, WIDTH, HEIGHT, 0, 0)
    _draw_water(pixels, WIDTH, HEIGHT, 1, 0)
    _draw_wall(pixels, WIDTH, HEIGHT, 2, 0)
    _draw_stone(pixels, WIDTH, HEIGHT, 3, 0)
    _draw_wood_floor(pixels, WIDTH, HEIGHT, 4, 0)
    _draw_tree_rgba(pixels, WIDTH, HEIGHT, 5, 0)
    _draw_sand(pixels, WIDTH, HEIGHT, 6, 0)
    _draw_dirt(pixels, WIDTH, HEIGHT, 7, 0)

    # Linha 1: natureza e montanhas (sobreposição RGBA transparente)
    _draw_bush_rgba(pixels, WIDTH, HEIGHT, 0, 1, berries=False)
    _draw_bush_rgba(pixels, WIDTH, HEIGHT, 1, 1, berries=True)
    _draw_flowers_rgba(pixels, WIDTH, HEIGHT, 2, 1)
    _draw_boulder_rgba(pixels, WIDTH, HEIGHT, 3, 1)
    _draw_pine_rgba(pixels, WIDTH, HEIGHT, 4, 1)
    _draw_stump_rgba(pixels, WIDTH, HEIGHT, 5, 1)
    _draw_mountain_rgba(pixels, WIDTH, HEIGHT, 6, 1, snow=False)
    _draw_mountain_rgba(pixels, WIDTH, HEIGHT, 7, 1, snow=True)

    # Linha 2: cercas, telhados e fachadas (sobreposição RGBA transparente)
    _draw_fence_rgba(pixels, WIDTH, HEIGHT, 0, 2, "h")
    _draw_fence_rgba(pixels, WIDTH, HEIGHT, 1, 2, "v")
    _draw_fence_rgba(pixels, WIDTH, HEIGHT, 2, 2, "corner")
    _draw_roof_rgba(
        pixels,
        WIDTH,
        HEIGHT,
        3,
        2,
        primary=(168, 62, 54, 255),
        highlight=(202, 92, 82, 255),
        shadow=(118, 40, 36, 255),
    )
    _draw_roof_rgba(
        pixels,
        WIDTH,
        HEIGHT,
        4,
        2,
        primary=(66, 98, 146, 255),
        highlight=(98, 134, 184, 255),
        shadow=(44, 68, 106, 255),
    )
    _draw_chimney_rgba(pixels, WIDTH, HEIGHT, 5, 2)
    _draw_window_rgba(pixels, WIDTH, HEIGHT, 6, 2)
    _draw_door_rgba(pixels, WIDTH, HEIGHT, 7, 2)

    # Linha 3: decorações e props de RPG (sobreposição RGBA transparente)
    _draw_signpost_rgba(pixels, WIDTH, HEIGHT, 0, 3)
    _draw_chest_rgba(pixels, WIDTH, HEIGHT, 1, 3)
    _draw_barrel_rgba(pixels, WIDTH, HEIGHT, 2, 3)
    _draw_crate_rgba(pixels, WIDTH, HEIGHT, 3, 3)
    _draw_lamp_rgba(pixels, WIDTH, HEIGHT, 4, 3)
    _draw_well_rgba(pixels, WIDTH, HEIGHT, 5, 3)
    _draw_campfire_rgba(pixels, WIDTH, HEIGHT, 6, 3)
    _draw_monument_rgba(pixels, WIDTH, HEIGHT, 7, 3)

    target.write_bytes(_make_png(WIDTH, HEIGHT, pixels))
    return target


def generate_default_autotile(output_path: Path | None = None) -> Path:
    """Gera a folha dedicada de autotile 64x64 RGBA (256x1024px, 4 terrenos verticais)."""
    target = (
        Path(output_path)
        if output_path is not None
        else Path("assets") / "tilesets" / "autotile_padrao.png"
    )
    target.parent.mkdir(parents=True, exist_ok=True)

    pixels = bytearray(AUTOTILE_WIDTH * AUTOTILE_HEIGHT * 4)

    terrains: list[tuple[Color, Color, Color]] = [
        # Grama
        ((66, 148, 70, 255), (44, 108, 48, 255), (102, 188, 96, 255)),
        # Água com borda orgânica
        ((40, 112, 190, 255), (156, 210, 244, 255), (84, 160, 228, 255)),
        # Estrada de terra
        ((150, 108, 68, 255), (112, 76, 46, 255), (178, 136, 92, 255)),
        # Parede / telhado
        ((118, 114, 126, 255), (68, 64, 76, 255), (152, 148, 160, 255)),
    ]

    for terrain_idx, (base_c, border_c, detail_c) in enumerate(terrains):
        for mask in range(16):
            col = mask % AUTOTILE_COLS
            row = terrain_idx * AUTOTILE_BLOCK_ROWS + (mask // AUTOTILE_COLS)
            _draw_autotile_variant(pixels, col, row, mask, base_c, border_c, detail_c)

    target.write_bytes(_make_png(AUTOTILE_WIDTH, AUTOTILE_HEIGHT, pixels))
    return target


if __name__ == "__main__":
    ts_path = generate_default_tileset()
    at_path = generate_default_autotile()
    print(f"Tileset gerado: {ts_path} ({WIDTH}x{HEIGHT}px, {COLS}x{ROWS} tiles de {TILE_SIZE}px)")
    print(
        f"Autotile gerado: {at_path} ({AUTOTILE_WIDTH}x{AUTOTILE_HEIGHT}px, "
        f"{AUTOTILE_COLS}x{AUTOTILE_TERRAIN_COUNT * AUTOTILE_BLOCK_ROWS} tiles de {TILE_SIZE}px)"
    )
