"""Gera os PNGs RGBA 32x32 padrão: tileset_padrao.png e autotile_padrao.png."""

from __future__ import annotations

import argparse
import colorsys
import math
import random
import struct
import sys
import zlib
from dataclasses import dataclass
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from core.autotile import (
    AUTOTILE_BLOCK_ROWS,
    AUTOTILE_COLS,
    BIT_EAST,
    BIT_NORTH,
    BIT_NORTHEAST,
    BIT_NORTHWEST,
    BIT_SOUTH,
    BIT_SOUTHEAST,
    BIT_SOUTHWEST,
    BIT_WEST,
    VARIANT_TO_MASK,
    get_autotile_cell_coords,
)

TILE_SIZE = 32
COLS = 8
ROWS = 4
WIDTH = COLS * TILE_SIZE
HEIGHT = ROWS * TILE_SIZE

AUTOTILE_TERRAIN_COUNT = 12
AUTOTILE_WIDTH = AUTOTILE_COLS * TILE_SIZE
AUTOTILE_HEIGHT = AUTOTILE_TERRAIN_COUNT * AUTOTILE_BLOCK_ROWS * TILE_SIZE

Color = tuple[int, int, int, int]
TRANSPARENT: Color = (0, 0, 0, 0)


@dataclass(frozen=True)
class AutotileSpec:
    """Especificação visual de um bloco vertical de autotile."""

    name: str
    kind: str  # terrain, wall, roof, fence, rail, vegetation
    base_color: Color
    border_color: Color
    detail_color: Color
    outer_color: Color | None = None
    pattern_id: int = 0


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
    for y in range(max(0, y0), min(TILE_SIZE, y0 + h)):
        for x in range(max(0, x0), min(TILE_SIZE, x0 + w)):
            _set_px(pixels, buf_w, buf_h, ox + x, oy + y, color)


def _draw_grass(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    _fill_tile(pixels, buf_w, buf_h, col, row, (66, 146, 70, 255))
    for i in range(12):
        gx = (i * 7 + 3) % (TILE_SIZE - 4)
        gy = (i * 11 + 4) % (TILE_SIZE - 5)
        _draw_rect(pixels, buf_w, buf_h, col, row, gx, gy, 2, 4, (96, 182, 92, 255))
        _draw_rect(pixels, buf_w, buf_h, col, row, gx + 1, gy + 2, 2, 3, (50, 118, 54, 255))


def _draw_water(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    _fill_tile(pixels, buf_w, buf_h, col, row, (38, 108, 186, 255))
    for y in (5, 13, 21, 27):
        _draw_rect(pixels, buf_w, buf_h, col, row, 3, y, 11, 2, (96, 170, 234, 255))
        _draw_rect(pixels, buf_w, buf_h, col, row, 17, y + 3, 10, 2, (72, 146, 214, 255))


def _draw_wall(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    _fill_tile(pixels, buf_w, buf_h, col, row, (108, 104, 114, 255))
    for by in range(0, TILE_SIZE, 8):
        _draw_rect(pixels, buf_w, buf_h, col, row, 0, by, TILE_SIZE, 1, (58, 54, 64, 255))
        _draw_rect(pixels, buf_w, buf_h, col, row, 0, by + 1, TILE_SIZE, 1, (132, 128, 138, 255))
        offset = 0 if (by // 8) % 2 == 0 else 8
        for bx in range(offset, TILE_SIZE, 16):
            _draw_rect(pixels, buf_w, buf_h, col, row, bx, by, 1, 8, (58, 54, 64, 255))


def _draw_stone(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    _fill_tile(pixels, buf_w, buf_h, col, row, (124, 128, 136, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 3, 4, 11, 9, (152, 156, 164, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 17, 6, 11, 10, (140, 144, 152, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 6, 17, 14, 11, (146, 150, 158, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 22, 19, 8, 9, (100, 104, 112, 255))


def _draw_wood_floor(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    _fill_tile(pixels, buf_w, buf_h, col, row, (158, 108, 66, 255))
    for y in range(0, TILE_SIZE, 8):
        _draw_rect(pixels, buf_w, buf_h, col, row, 0, y, TILE_SIZE, 1, (108, 68, 38, 255))
        shade = (174, 124, 80, 255) if (y // 8) % 2 == 0 else (144, 96, 56, 255)
        _draw_rect(pixels, buf_w, buf_h, col, row, 0, y + 1, TILE_SIZE, 7, shade)
        _draw_rect(
            pixels, buf_w, buf_h, col, row, (y * 5 + 7) % 28, y + 1, 1, 7, (108, 68, 38, 255)
        )


def _draw_tree_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Árvore com fundo transparente RGBA real para sobreposição em camadas superiores."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    # Tronco
    _draw_rect(pixels, buf_w, buf_h, col, row, 12, 19, 8, 11, (104, 66, 38, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 14, 19, 3, 11, (128, 86, 52, 255))
    # Copa sombreada
    _draw_rect(pixels, buf_w, buf_h, col, row, 5, 4, 22, 17, (30, 96, 42, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 3, 8, 26, 11, (44, 128, 56, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 7, 6, 17, 9, (68, 164, 72, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 10, 7, 9, 4, (106, 198, 98, 255))


def _draw_sand(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    _fill_tile(pixels, buf_w, buf_h, col, row, (218, 198, 132, 255))
    for i in range(12):
        px = (i * 7 + 2) % (TILE_SIZE - 2)
        py = (i * 11 + 5) % (TILE_SIZE - 2)
        _draw_rect(pixels, buf_w, buf_h, col, row, px, py, 2, 2, (194, 172, 106, 255))


def _draw_dirt(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    _fill_tile(pixels, buf_w, buf_h, col, row, (132, 92, 58, 255))
    for i in range(10):
        px = (i * 9 + 3) % (TILE_SIZE - 3)
        py = (i * 7 + 2) % (TILE_SIZE - 3)
        _draw_rect(pixels, buf_w, buf_h, col, row, px, py, 3, 2, (106, 70, 42, 255))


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
    _draw_rect(pixels, buf_w, buf_h, col, row, 5, 13, 22, 14, (28, 92, 42, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 8, 9, 16, 16, (42, 126, 56, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 3, 16, 26, 10, (36, 112, 48, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 10, 11, 12, 7, (72, 164, 76, 255))
    if berries:
        for bx, by in ((9, 15), (15, 13), (21, 17), (12, 21), (19, 22)):
            _draw_rect(pixels, buf_w, buf_h, col, row, bx, by, 3, 3, (206, 44, 52, 255))
            _draw_rect(pixels, buf_w, buf_h, col, row, bx + 1, by + 1, 1, 1, (244, 128, 124, 255))


def _draw_flowers_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Tufo de flores silvestres com transparência RGBA."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    blossoms = (
        (8, 11, (240, 210, 62, 255)),
        (19, 9, (232, 86, 112, 255)),
        (13, 19, (124, 186, 246, 255)),
        (22, 20, (244, 236, 112, 255)),
    )
    for fx, fy, petal in blossoms:
        _draw_rect(pixels, buf_w, buf_h, col, row, fx + 2, fy + 4, 1, 6, (50, 134, 56, 255))
        _draw_rect(pixels, buf_w, buf_h, col, row, fx, fy + 1, 5, 3, petal)
        _draw_rect(pixels, buf_w, buf_h, col, row, fx + 1, fy, 3, 5, petal)
        _draw_rect(pixels, buf_w, buf_h, col, row, fx + 2, fy + 2, 1, 1, (255, 246, 210, 255))


def _draw_boulder_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Rocha sombreada com transparência RGBA."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 6, 13, 20, 14, (86, 92, 102, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 9, 9, 14, 17, (118, 124, 134, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 11, 11, 8, 6, (158, 164, 174, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 8, 23, 17, 4, (64, 68, 76, 255))


def _draw_pine_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Pinheiro em camadas triangulares com fundo transparente RGBA."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 14, 23, 5, 7, (98, 62, 36, 255))
    for i in range(9):
        half = 2 + i
        _draw_rect(
            pixels, buf_w, buf_h, col, row, 16 - half, 3 + i, half * 2, 1, (32, 98, 52, 255)
        )
    for i in range(9):
        half = 3 + i
        _draw_rect(
            pixels, buf_w, buf_h, col, row, 16 - half, 10 + i, half * 2, 1, (26, 84, 46, 255)
        )
    for i in range(7):
        half = 5 + i
        _draw_rect(
            pixels, buf_w, buf_h, col, row, 16 - half, 17 + i, half * 2, 1, (44, 122, 66, 255)
        )


def _draw_stump_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Toco de árvore com anéis internos e transparência RGBA."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 8, 15, 16, 12, (104, 66, 38, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 6, 23, 20, 4, (82, 50, 28, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 9, 12, 14, 5, (194, 152, 104, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 12, 13, 8, 3, (162, 118, 74, 255))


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
    for step in range(22):
        y = 6 + step
        half = 1 + (step * 13) // 22
        left_x = 16 - half
        _draw_rect(pixels, buf_w, buf_h, col, row, left_x, y, half, 1, (118, 112, 118, 255))
        _draw_rect(pixels, buf_w, buf_h, col, row, 16, y, half, 1, (82, 78, 88, 255))
        if snow and step < 8:
            snow_w = max(1, half)
            _draw_rect(
                pixels, buf_w, buf_h, col, row, 16 - snow_w, y, snow_w * 2, 1, (238, 244, 252, 255)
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
        _draw_rect(pixels, buf_w, buf_h, col, row, 0, 11, TILE_SIZE, 4, light)
        _draw_rect(pixels, buf_w, buf_h, col, row, 0, 19, TILE_SIZE, 4, light)
        for px in (5, 22):
            _draw_rect(pixels, buf_w, buf_h, col, row, px, 7, 5, 21, dark)
            _draw_rect(pixels, buf_w, buf_h, col, row, px + 1, 8, 3, 19, light)
    elif mode == "v":
        _draw_rect(pixels, buf_w, buf_h, col, row, 13, 0, 6, TILE_SIZE, dark)
        _draw_rect(pixels, buf_w, buf_h, col, row, 14, 0, 4, TILE_SIZE, light)
        for py in (5, 21):
            _draw_rect(pixels, buf_w, buf_h, col, row, 11, py, 10, 5, dark)
            _draw_rect(pixels, buf_w, buf_h, col, row, 12, py + 1, 8, 3, light)
    else:
        _draw_rect(pixels, buf_w, buf_h, col, row, 13, 11, 19, 4, light)
        _draw_rect(pixels, buf_w, buf_h, col, row, 13, 19, 19, 4, light)
        _draw_rect(pixels, buf_w, buf_h, col, row, 13, 11, 6, 21, dark)
        _draw_rect(pixels, buf_w, buf_h, col, row, 12, 7, 8, 21, dark)
        _draw_rect(pixels, buf_w, buf_h, col, row, 13, 8, 6, 19, light)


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
    for step in range(22):
        y = 5 + step
        inset = max(0, 9 - step)
        width = TILE_SIZE - inset * 2
        color = highlight if step % 4 == 0 else (shadow if step % 4 == 3 else primary)
        _draw_rect(pixels, buf_w, buf_h, col, row, inset, y, width, 1, color)
    _draw_rect(pixels, buf_w, buf_h, col, row, 1, 27, TILE_SIZE - 2, 3, shadow)


def _draw_chimney_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Chaminé de tijolos com fumaça sutil em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 14, 3, 5, 4, (220, 224, 232, 160))
    _draw_rect(pixels, buf_w, buf_h, col, row, 12, 6, 7, 4, (210, 214, 224, 185))
    _draw_rect(pixels, buf_w, buf_h, col, row, 9, 11, 14, 3, (92, 56, 52, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 10, 14, 12, 15, (148, 76, 62, 255))
    for by in (18, 23):
        _draw_rect(pixels, buf_w, buf_h, col, row, 10, by, 12, 1, (92, 56, 52, 255))


def _draw_window_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Janela com moldura de madeira e vidro azulado em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 7, 7, 18, 18, (104, 66, 38, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 9, 9, 14, 14, (112, 184, 232, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 10, 10, 5, 5, (176, 224, 252, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 15, 9, 2, 14, (104, 66, 38, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 9, 15, 14, 2, (104, 66, 38, 255))


def _draw_door_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Porta de madeira com ferragens em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 7, 5, 18, 25, (88, 54, 30, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 9, 7, 14, 23, (148, 96, 54, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 15, 7, 1, 23, (88, 54, 30, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 19, 17, 3, 3, (230, 198, 72, 255))


def _draw_signpost_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Placa indicativa de madeira em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 14, 15, 4, 14, (104, 66, 38, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 6, 7, 20, 11, (164, 114, 66, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 8, 9, 16, 2, (96, 62, 34, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 8, 13, 12, 2, (96, 62, 34, 255))


def _draw_chest_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Baú de tesouro com moldura dourada em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 6, 11, 20, 15, (124, 72, 34, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 7, 12, 18, 5, (162, 98, 48, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 6, 17, 20, 2, (226, 190, 62, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 14, 16, 4, 5, (242, 212, 92, 255))


def _draw_barrel_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Barril de madeira com aros metálicos em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 8, 8, 16, 20, (146, 94, 52, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 10, 7, 12, 3, (180, 128, 78, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 8, 13, 16, 2, (84, 90, 100, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 8, 21, 16, 2, (84, 90, 100, 255))


def _draw_crate_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Engradado de madeira em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 6, 8, 20, 20, (166, 118, 66, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 6, 8, 20, 2, (112, 74, 38, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 6, 26, 20, 2, (112, 74, 38, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 6, 8, 2, 20, (112, 74, 38, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 24, 8, 2, 20, (112, 74, 38, 255))
    for i in range(14):
        _draw_rect(pixels, buf_w, buf_h, col, row, 9 + i, 11 + i, 2, 2, (124, 84, 44, 255))


def _draw_lamp_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Poste de lampião com brilho quente em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 11, 4, 10, 10, (255, 226, 118, 110))
    _draw_rect(pixels, buf_w, buf_h, col, row, 13, 6, 6, 6, (255, 232, 126, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 12, 5, 8, 2, (64, 68, 78, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 15, 12, 3, 16, (64, 68, 78, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 11, 26, 10, 3, (52, 56, 66, 255))


def _draw_well_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Poço de pedra com água interna em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 6, 15, 20, 12, (118, 122, 132, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 8, 17, 16, 5, (42, 114, 188, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 7, 6, 2, 12, (104, 66, 38, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 23, 6, 2, 12, (104, 66, 38, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 5, 4, 22, 4, (152, 68, 56, 255))


def _draw_campfire_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Fogueira acesa com lenha e chamas em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 7, 21, 18, 4, (112, 68, 36, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 10, 19, 12, 7, (92, 54, 28, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 10, 11, 12, 10, (236, 102, 34, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 12, 8, 8, 11, (250, 174, 44, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 14, 12, 4, 6, (255, 242, 136, 255))


def _draw_monument_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Marco / obelisco de pedra com detalhes em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 8, 24, 16, 5, (110, 116, 126, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 11, 8, 10, 17, (148, 154, 164, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 13, 5, 6, 4, (176, 182, 192, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 14, 12, 4, 7, (86, 156, 212, 255))


def _blend_color(c1: Color, c2: Color, t: float) -> Color:
    """Interpola linearmente duas cores RGBA."""
    inv = 1.0 - t
    return (
        int(c1[0] * inv + c2[0] * t),
        int(c1[1] * inv + c2[1] * t),
        int(c1[2] * inv + c2[2] * t),
        int(c1[3] * inv + c2[3] * t),
    )


def _hsv_to_rgba(h: float, s: float, v: float, a: int = 255) -> Color:
    """Converte HSV (0..1) em tupla RGBA (0..255)."""
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, max(0.0, min(1.0, s)), max(0.0, min(1.0, v)))
    return (int(r * 255), int(g * 255), int(b * 255), a)


def _shift_color(
    color: Color, hue_delta: float, sat_scale: float = 1.0, val_scale: float = 1.0
) -> Color:
    """Aplica deslocamento determinístico de matiz/saturação/brilho preservando alpha."""
    if color[3] == 0:
        return color
    h, s, v = colorsys.rgb_to_hsv(color[0] / 255.0, color[1] / 255.0, color[2] / 255.0)
    return _hsv_to_rgba(h + hue_delta, s * sat_scale, v * val_scale, color[3])


def _recolor_tile(
    pixels: bytearray,
    buf_w: int,
    col: int,
    row: int,
    hue_delta: float,
    sat_scale: float,
    val_scale: float,
    variant_idx: int,
) -> None:
    """Recolore pixels opacos de um tile 32x32 preservando transparência RGBA real."""
    ox, oy = col * TILE_SIZE, row * TILE_SIZE
    accent_applied = False
    for y in range(TILE_SIZE):
        for x in range(TILE_SIZE):
            idx = ((oy + y) * buf_w + (ox + x)) * 4
            a = pixels[idx + 3]
            if a == 0:
                continue
            r, g, b = pixels[idx], pixels[idx + 1], pixels[idx + 2]
            nr, ng, nb, na = _shift_color((r, g, b, a), hue_delta, sat_scale, val_scale)
            if not accent_applied and ((x + y + variant_idx) % 7 == 0):
                nr = (nr + (variant_idx * 17) % 31) % 256
                ng = (ng + (variant_idx * 23) % 31) % 256
                accent_applied = True
            pixels[idx : idx + 4] = bytes((nr, ng, nb, na))


def _draw_autotile_variant(
    pixels: bytearray,
    col: int,
    row: int,
    mask: int,
    base_color: Color,
    border_color: Color,
    detail_color: Color,
    *,
    buf_w: int = AUTOTILE_WIDTH,
    buf_h: int = AUTOTILE_HEIGHT,
    is_overlay: bool = False,
    outer_color: Color | None = None,
    pattern_id: int = 0,
) -> None:
    """Desenha uma variante 8-vizinhos.

    Terrenos base (`is_overlay=False`) preenchem toda a célula 32x32 com transição suave
    estilo RPG Maker nas bordas (sem pixels transparentes). Elementos de sobreposição
    (`is_overlay=True`) preservam fundo transparente RGBA real (`alpha == 0`).
    """
    bg_color = (
        TRANSPARENT
        if is_overlay
        else (outer_color if outer_color is not None else _blend_color(border_color, (96, 74, 52, 255), 0.35))
    )
    _fill_tile(pixels, buf_w, buf_h, col, row, bg_color)

    pad = 4
    border_w = 3
    x0 = 0 if (mask & BIT_WEST) else pad
    x1 = TILE_SIZE if (mask & BIT_EAST) else TILE_SIZE - pad
    y0 = 0 if (mask & BIT_NORTH) else pad
    y1 = TILE_SIZE if (mask & BIT_SOUTH) else TILE_SIZE - pad

    inner_ne = bool((mask & BIT_NORTH) and (mask & BIT_EAST) and not (mask & BIT_NORTHEAST))
    inner_se = bool((mask & BIT_SOUTH) and (mask & BIT_EAST) and not (mask & BIT_SOUTHEAST))
    inner_sw = bool((mask & BIT_SOUTH) and (mask & BIT_WEST) and not (mask & BIT_SOUTHWEST))
    inner_nw = bool((mask & BIT_NORTH) and (mask & BIT_WEST) and not (mask & BIT_NORTHWEST))

    soft_edge = _blend_color(bg_color, border_color, 0.5) if not is_overlay else border_color
    inner_edge = _blend_color(border_color, base_color, 0.45)

    for y in range(TILE_SIZE):
        for x in range(TILE_SIZE):
            ox, oy = col * TILE_SIZE + x, row * TILE_SIZE + y
            in_main = x0 <= x < x1 and y0 <= y < y1
            in_inner_cut = (
                (inner_ne and x >= TILE_SIZE - pad and y < pad)
                or (inner_se and x >= TILE_SIZE - pad and y >= TILE_SIZE - pad)
                or (inner_sw and x < pad and y >= TILE_SIZE - pad)
                or (inner_nw and x < pad and y < pad)
            )

            if not in_main or in_inner_cut:
                if not is_overlay:
                    # Textura sutil na borda externa complementar (sem alpha == 0)
                    dist_x = max(x0 - x, x - (x1 - 1), 0)
                    dist_y = max(y0 - y, y - (y1 - 1), 0)
                    if max(dist_x, dist_y) == 1:
                        _set_px(pixels, buf_w, buf_h, ox, oy, soft_edge)
                    elif ((x * 5 + y * 11) % 23) == 0:
                        _set_px(
                            pixels,
                            buf_w,
                            buf_h,
                            ox,
                            oy,
                            _blend_color(bg_color, border_color, 0.25),
                        )
                continue

            dist_border = TILE_SIZE
            if not (mask & BIT_WEST):
                dist_border = min(dist_border, x - x0)
            if not (mask & BIT_EAST):
                dist_border = min(dist_border, (x1 - 1) - x)
            if not (mask & BIT_NORTH):
                dist_border = min(dist_border, y - y0)
            if not (mask & BIT_SOUTH):
                dist_border = min(dist_border, (y1 - 1) - y)
            if inner_ne and x >= TILE_SIZE - pad - border_w and y < pad + border_w:
                dist_border = min(dist_border, max((TILE_SIZE - pad - 1) - x, y - pad))
            if inner_se and x >= TILE_SIZE - pad - border_w and y >= TILE_SIZE - pad - border_w:
                dist_border = min(
                    dist_border, max((TILE_SIZE - pad - 1) - x, (TILE_SIZE - pad - 1) - y)
                )
            if inner_sw and x < pad + border_w and y >= TILE_SIZE - pad - border_w:
                dist_border = min(dist_border, max(x - pad, (TILE_SIZE - pad - 1) - y))
            if inner_nw and x < pad + border_w and y < pad + border_w:
                dist_border = min(dist_border, max(x - pad, y - pad))

            if dist_border == 0:
                color = border_color
            elif dist_border < border_w:
                color = inner_edge
            else:
                pat = pattern_id % 5
                if pat == 1:
                    is_detail = ((y + pattern_id) % 6 == 0) and ((x + y) % 9 < 4)
                elif pat == 2:
                    is_detail = ((x * 3 + y * 5 + pattern_id) % 19) < 2
                elif pat == 3:
                    is_detail = ((x // 4 + y // 4 + pattern_id) % 3 == 0) and (
                        x % 4 == 0 or y % 4 == 0
                    )
                elif pat == 4:
                    is_detail = ((x + y * 2 + pattern_id) % 13) == 0
                else:
                    is_detail = ((x * 7 + y * 13 + pattern_id * 3) % 29) < 3
                color = detail_color if is_detail else base_color
            _set_px(pixels, buf_w, buf_h, ox, oy, color)


def _draw_autotile_wall(
    pixels: bytearray,
    col: int,
    row: int,
    mask: int,
    spec: AutotileSpec,
    *,
    buf_w: int,
    buf_h: int,
) -> None:
    """Renderizador estrutural de parede de tijolos/pedra conectável."""
    _fill_tile(pixels, buf_w, buf_h, col, row, spec.base_color)
    mortar = spec.border_color
    highlight = spec.detail_color
    brick_h = 8 if spec.pattern_id % 2 == 0 else 6

    for y in range(TILE_SIZE):
        for x in range(TILE_SIZE):
            ox, oy = col * TILE_SIZE + x, row * TILE_SIZE + y
            row_idx = y // brick_h
            offset = 0 if row_idx % 2 == 0 else 8
            is_mortar = (y % brick_h == 0) or ((x + offset) % 16 == 0)
            is_top_cap = not (mask & BIT_NORTH) and y < 4
            is_bottom_edge = not (mask & BIT_SOUTH) and y >= TILE_SIZE - 3
            is_left_edge = not (mask & BIT_WEST) and x < 2
            is_right_edge = not (mask & BIT_EAST) and x >= TILE_SIZE - 2

            if is_left_edge or is_right_edge or is_bottom_edge:
                color = mortar
            elif is_top_cap:
                color = highlight if y < 2 else _blend_color(spec.base_color, highlight, 0.5)
            elif is_mortar:
                color = mortar
            elif y % brick_h == 1:
                color = highlight
            else:
                color = spec.base_color
            _set_px(pixels, buf_w, buf_h, ox, oy, color)


def _draw_autotile_roof(
    pixels: bytearray,
    col: int,
    row: int,
    mask: int,
    spec: AutotileSpec,
    *,
    buf_w: int,
    buf_h: int,
) -> None:
    """Renderizador estrutural de telhado com telhas e recortes transparentes RGBA."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    pad = 3
    x0 = 0 if (mask & BIT_WEST) else pad
    x1 = TILE_SIZE if (mask & BIT_EAST) else TILE_SIZE - pad
    y0 = 0 if (mask & BIT_NORTH) else pad
    y1 = TILE_SIZE if (mask & BIT_SOUTH) else TILE_SIZE - pad

    for y in range(y0, y1):
        for x in range(x0, x1):
            ox, oy = col * TILE_SIZE + x, row * TILE_SIZE + y
            is_eave = not (mask & BIT_SOUTH) and y >= y1 - 3
            is_ridge = not (mask & BIT_NORTH) and y < y0 + 2
            shingle_row = (y + spec.pattern_id) % 6
            shingle_col = (x + (y // 6) * 4) % 8
            if is_eave or shingle_row == 5 or shingle_col == 0:
                color = spec.border_color
            elif is_ridge or shingle_row == 0:
                color = spec.detail_color
            else:
                color = spec.base_color
            _set_px(pixels, buf_w, buf_h, ox, oy, color)


def _draw_autotile_fence(
    pixels: bytearray,
    col: int,
    row: int,
    mask: int,
    spec: AutotileSpec,
    *,
    buf_w: int,
    buf_h: int,
) -> None:
    """Renderizador estrutural de cerca conectável com fundo transparente RGBA."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    post_dark = spec.border_color
    post_light = spec.base_color
    accent = spec.detail_color

    # Travessas horizontais para W e E
    if mask & BIT_WEST:
        _draw_rect(pixels, buf_w, buf_h, col, row, 0, 11, 16, 4, post_dark)
        _draw_rect(pixels, buf_w, buf_h, col, row, 0, 12, 16, 2, post_light)
        _draw_rect(pixels, buf_w, buf_h, col, row, 0, 19, 16, 4, post_dark)
        _draw_rect(pixels, buf_w, buf_h, col, row, 0, 20, 16, 2, post_light)
    if mask & BIT_EAST:
        _draw_rect(pixels, buf_w, buf_h, col, row, 16, 11, 16, 4, post_dark)
        _draw_rect(pixels, buf_w, buf_h, col, row, 16, 12, 16, 2, post_light)
        _draw_rect(pixels, buf_w, buf_h, col, row, 16, 19, 16, 4, post_dark)
        _draw_rect(pixels, buf_w, buf_h, col, row, 16, 20, 16, 2, post_light)

    # Travessas verticais para N e S
    if mask & BIT_NORTH:
        _draw_rect(pixels, buf_w, buf_h, col, row, 13, 0, 6, 16, post_dark)
        _draw_rect(pixels, buf_w, buf_h, col, row, 14, 0, 4, 16, post_light)
    if mask & BIT_SOUTH:
        _draw_rect(pixels, buf_w, buf_h, col, row, 13, 16, 6, 16, post_dark)
        _draw_rect(pixels, buf_w, buf_h, col, row, 14, 16, 4, 16, post_light)

    # Poste central sempre visível
    _draw_rect(pixels, buf_w, buf_h, col, row, 12, 7, 8, 19, post_dark)
    _draw_rect(pixels, buf_w, buf_h, col, row, 13, 8, 6, 17, post_light)
    _draw_rect(pixels, buf_w, buf_h, col, row, 14, 8, 4, 2, accent)


def _draw_autotile_rail(
    pixels: bytearray,
    col: int,
    row: int,
    mask: int,
    spec: AutotileSpec,
    *,
    buf_w: int,
    buf_h: int,
) -> None:
    """Renderizador estrutural de trilhos de trem conectáveis com fundo transparente RGBA."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    sleeper = spec.base_color
    rail_dark = spec.border_color
    rail_shine = spec.detail_color

    conn_n = bool(mask & BIT_NORTH)
    conn_s = bool(mask & BIT_SOUTH)
    conn_w = bool(mask & BIT_WEST)
    conn_e = bool(mask & BIT_EAST)

    # Sem conexões: desenha trecho vertical padrão para visualização limpa
    if not (conn_n or conn_s or conn_w or conn_e):
        conn_n = conn_s = True

    if conn_n or conn_s:
        y_start = 0 if conn_n else 10
        y_end = TILE_SIZE if conn_s else 22
        for sy in range(y_start + 2, y_end, 6):
            _draw_rect(pixels, buf_w, buf_h, col, row, 6, sy, 20, 3, sleeper)
        _draw_rect(pixels, buf_w, buf_h, col, row, 9, y_start, 3, y_end - y_start, rail_dark)
        _draw_rect(pixels, buf_w, buf_h, col, row, 10, y_start, 1, y_end - y_start, rail_shine)
        _draw_rect(pixels, buf_w, buf_h, col, row, 20, y_start, 3, y_end - y_start, rail_dark)
        _draw_rect(pixels, buf_w, buf_h, col, row, 21, y_start, 1, y_end - y_start, rail_shine)

    if conn_w or conn_e:
        x_start = 0 if conn_w else 10
        x_end = TILE_SIZE if conn_e else 22
        for sx in range(x_start + 2, x_end, 6):
            _draw_rect(pixels, buf_w, buf_h, col, row, sx, 6, 3, 20, sleeper)
        _draw_rect(pixels, buf_w, buf_h, col, row, x_start, 9, x_end - x_start, 3, rail_dark)
        _draw_rect(pixels, buf_w, buf_h, col, row, x_start, 10, x_end - x_start, 1, rail_shine)
        _draw_rect(pixels, buf_w, buf_h, col, row, x_start, 20, x_end - x_start, 3, rail_dark)
        _draw_rect(pixels, buf_w, buf_h, col, row, x_start, 21, x_end - x_start, 1, rail_shine)


def _draw_autotile_vegetation(
    pixels: bytearray,
    col: int,
    row: int,
    mask: int,
    spec: AutotileSpec,
    *,
    buf_w: int,
    buf_h: int,
) -> None:
    """Renderizador estrutural de vegetação conectável (árvores, arbustos, flores) RGBA."""
    _draw_autotile_variant(
        pixels,
        col,
        row,
        mask,
        spec.base_color,
        spec.border_color,
        spec.detail_color,
        buf_w=buf_w,
        buf_h=buf_h,
        is_overlay=True,
    )
    # Adiciona tufos/flores/frutos extras para diferenciar claramente de terrenos lisos
    for i in range(4):
        fx = 7 + ((i * 7 + spec.pattern_id * 3) % 18)
        fy = 7 + ((i * 5 + spec.pattern_id * 5) % 18)
        _draw_rect(pixels, buf_w, buf_h, col, row, fx, fy, 3, 3, spec.detail_color)


def _draw_autotile_by_spec(
    pixels: bytearray,
    col: int,
    row: int,
    mask: int,
    spec: AutotileSpec,
    *,
    buf_w: int,
    buf_h: int,
) -> None:
    """Despacha o desenho da variante para o renderizador estrutural correspondente."""
    if spec.kind == "wall":
        _draw_autotile_wall(pixels, col, row, mask, spec, buf_w=buf_w, buf_h=buf_h)
    elif spec.kind == "roof":
        _draw_autotile_roof(pixels, col, row, mask, spec, buf_w=buf_w, buf_h=buf_h)
    elif spec.kind == "fence":
        _draw_autotile_fence(pixels, col, row, mask, spec, buf_w=buf_w, buf_h=buf_h)
    elif spec.kind == "rail":
        _draw_autotile_rail(pixels, col, row, mask, spec, buf_w=buf_w, buf_h=buf_h)
    elif spec.kind == "vegetation":
        _draw_autotile_vegetation(pixels, col, row, mask, spec, buf_w=buf_w, buf_h=buf_h)
    else:
        _draw_autotile_variant(
            pixels,
            col,
            row,
            mask,
            spec.base_color,
            spec.border_color,
            spec.detail_color,
            buf_w=buf_w,
            buf_h=buf_h,
            is_overlay=False,
            outer_color=spec.outer_color,
            pattern_id=spec.pattern_id,
        )


def _draw_table_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Mesa de madeira em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 4, 9, 24, 10, (156, 102, 58, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 5, 10, 22, 3, (182, 128, 78, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 6, 19, 3, 9, (108, 68, 36, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 23, 19, 3, 9, (108, 68, 36, 255))


def _draw_chair_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Cadeira de madeira em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 10, 6, 12, 10, (148, 96, 52, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 9, 15, 14, 5, (176, 122, 72, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 10, 20, 3, 8, (104, 64, 34, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 19, 20, 3, 8, (104, 64, 34, 255))


def _draw_bed_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Cama com lençol e travesseiro em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 6, 5, 20, 23, (112, 70, 38, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 8, 7, 16, 6, (238, 238, 244, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 8, 13, 16, 13, (186, 56, 64, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 8, 13, 16, 3, (226, 226, 234, 255))


def _draw_bookshelf_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Estante de livros em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 5, 4, 22, 25, (116, 74, 40, 255))
    for sy in (7, 14, 21):
        _draw_rect(pixels, buf_w, buf_h, col, row, 7, sy, 18, 5, (74, 48, 26, 255))
        _draw_rect(pixels, buf_w, buf_h, col, row, 8, sy + 1, 3, 4, (196, 64, 64, 255))
        _draw_rect(pixels, buf_w, buf_h, col, row, 12, sy + 1, 3, 4, (68, 134, 206, 255))
        _draw_rect(pixels, buf_w, buf_h, col, row, 16, sy + 1, 3, 4, (74, 168, 86, 255))
        _draw_rect(pixels, buf_w, buf_h, col, row, 20, sy + 1, 4, 4, (222, 186, 68, 255))


def _draw_cabinet_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Armário de madeira com puxadores em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 6, 6, 20, 22, (132, 86, 48, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 8, 8, 7, 18, (158, 108, 62, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 17, 8, 7, 18, (158, 108, 62, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 13, 15, 2, 3, (228, 194, 72, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 17, 15, 2, 3, (228, 194, 72, 255))


def _draw_rug_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Tapete decorativo com borda dourada em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 4, 7, 24, 18, (162, 46, 54, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 6, 9, 20, 14, (218, 180, 68, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 8, 11, 16, 10, (142, 38, 46, 255))


def _draw_bench_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Banco de praça em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 4, 11, 24, 5, (152, 100, 56, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 4, 17, 24, 4, (176, 122, 72, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 6, 21, 3, 6, (72, 76, 86, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 23, 21, 3, 6, (72, 76, 86, 255))


def _draw_fountain_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Fonte de pedra com água em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 4, 14, 24, 13, (132, 138, 148, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 6, 16, 20, 8, (54, 134, 214, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 14, 7, 4, 12, (162, 168, 178, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 12, 6, 8, 3, (124, 196, 246, 255))


def _draw_statue_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Estátua de pedra sobre pedestal em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 7, 22, 18, 6, (112, 118, 128, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 11, 12, 10, 11, (158, 164, 174, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 13, 6, 6, 6, (182, 188, 198, 255))


def _draw_banner_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Estandarte / bandeira medieval em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 8, 4, 3, 25, (112, 74, 42, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 11, 6, 14, 12, (194, 48, 56, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 14, 9, 6, 5, (236, 198, 66, 255))


def _draw_pot_plant_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Vaso de planta decorativo em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 10, 18, 12, 10, (168, 86, 54, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 9, 16, 14, 3, (192, 104, 68, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 9, 8, 14, 9, (52, 148, 64, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 12, 5, 8, 6, (82, 182, 86, 255))


def _draw_sack_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Saco de suprimentos em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 8, 13, 16, 14, (192, 162, 114, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 11, 9, 10, 5, (176, 146, 98, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 11, 13, 10, 2, (124, 82, 46, 255))


def _draw_anvil_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Bigorna de ferreiro em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 5, 11, 22, 6, (86, 92, 104, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 10, 17, 12, 6, (68, 72, 82, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 7, 23, 18, 4, (54, 58, 68, 255))


def _draw_arch_door_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Porta em arco com moldura de pedra em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 6, 6, 20, 24, (108, 112, 122, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 9, 9, 14, 21, (118, 72, 40, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 11, 7, 10, 3, (118, 72, 40, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 19, 18, 2, 3, (230, 198, 72, 255))


def _draw_stained_window_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Janela vitral colorida em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 7, 6, 18, 20, (82, 86, 96, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 9, 8, 7, 8, (226, 84, 96, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 16, 8, 7, 8, (88, 176, 236, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 9, 16, 7, 8, (242, 206, 74, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 16, 16, 7, 8, (96, 194, 118, 255))


def _draw_open_chest_rgba(pixels: bytearray, buf_w: int, buf_h: int, col: int, row: int) -> None:
    """Baú aberto com ouro em RGBA transparente."""
    _fill_tile(pixels, buf_w, buf_h, col, row, TRANSPARENT)
    _draw_rect(pixels, buf_w, buf_h, col, row, 6, 8, 20, 7, (148, 90, 44, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 7, 13, 18, 4, (246, 208, 64, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 6, 16, 20, 10, (124, 72, 34, 255))
    _draw_rect(pixels, buf_w, buf_h, col, row, 6, 16, 20, 2, (226, 190, 62, 255))


def _base_tile_drawers() -> list:
    """Retorna os 32 desenhadores padrão de objetos únicos RGBA."""
    return [
        _draw_door_rgba,
        _draw_arch_door_rgba,
        _draw_window_rgba,
        _draw_stained_window_rgba,
        _draw_chimney_rgba,
        _draw_signpost_rgba,
        _draw_chest_rgba,
        _draw_open_chest_rgba,
        _draw_table_rgba,
        _draw_chair_rgba,
        _draw_bed_rgba,
        _draw_bookshelf_rgba,
        _draw_cabinet_rgba,
        _draw_rug_rgba,
        _draw_barrel_rgba,
        _draw_crate_rgba,
        _draw_lamp_rgba,
        _draw_well_rgba,
        _draw_campfire_rgba,
        _draw_monument_rgba,
        _draw_bench_rgba,
        _draw_fountain_rgba,
        _draw_statue_rgba,
        _draw_banner_rgba,
        _draw_boulder_rgba,
        _draw_stump_rgba,
        lambda p, w, h, c, r: _draw_fence_rgba(p, w, h, c, r, "h"),
        lambda p, w, h, c, r: _draw_fence_rgba(p, w, h, c, r, "v"),
        lambda p, w, h, c, r: _draw_fence_rgba(p, w, h, c, r, "corner"),
        _draw_pot_plant_rgba,
        _draw_sack_rgba,
        _draw_anvil_rgba,
    ]


def generate_default_tileset(
    output_path: Path | None = None,
    *,
    tile_count: int = COLS * ROWS,
    seed: int = 42,
) -> Path:
    """Gera o tileset 32x32 RGBA contendo objetos únicos/pontuais com variação procedural."""
    if tile_count < 1:
        raise ValueError("tile_count deve ser >= 1")

    target = (
        Path(output_path)
        if output_path is not None
        else Path("assets") / "tilesets" / "tileset_padrao.png"
    )
    target.parent.mkdir(parents=True, exist_ok=True)

    cols = COLS
    rows = math.ceil(tile_count / cols)
    buf_w = cols * TILE_SIZE
    buf_h = rows * TILE_SIZE
    pixels = bytearray(buf_w * buf_h * 4)

    drawers = _base_tile_drawers()
    rng = random.Random(seed)
    golden_ratio = 0.6180339887498949

    for idx in range(tile_count):
        col = idx % cols
        row = idx // cols
        drawers[idx % len(drawers)](pixels, buf_w, buf_h, col, row)

        if idx >= len(drawers) or seed != 42:
            hue_delta = ((idx * golden_ratio) + rng.uniform(0.05, 0.95)) % 1.0
            sat_scale = rng.uniform(0.75, 1.25)
            val_scale = rng.uniform(0.78, 1.18)
            _recolor_tile(pixels, buf_w, col, row, hue_delta, sat_scale, val_scale, idx + 1)

    target.write_bytes(_make_png(buf_w, buf_h, pixels))
    return target


DEFAULT_AUTOTILE_SPECS: tuple[AutotileSpec, ...] = (
    AutotileSpec(
        "grama",
        "terrain",
        (66, 148, 70, 255),
        (44, 108, 48, 255),
        (102, 188, 96, 255),
        outer_color=(126, 92, 58, 255),
        pattern_id=0,
    ),
    AutotileSpec(
        "agua",
        "terrain",
        (40, 112, 190, 255),
        (156, 210, 244, 255),
        (84, 160, 228, 255),
        outer_color=(206, 186, 124, 255),
        pattern_id=1,
    ),
    AutotileSpec(
        "areia",
        "terrain",
        (218, 198, 132, 255),
        (176, 152, 92, 255),
        (236, 220, 158, 255),
        outer_color=(142, 110, 68, 255),
        pattern_id=2,
    ),
    AutotileSpec(
        "terra",
        "terrain",
        (132, 92, 58, 255),
        (96, 64, 38, 255),
        (156, 114, 76, 255),
        outer_color=(72, 138, 68, 255),
        pattern_id=3,
    ),
    AutotileSpec(
        "estrada",
        "terrain",
        (164, 132, 92, 255),
        (118, 88, 56, 255),
        (192, 164, 124, 255),
        outer_color=(78, 144, 72, 255),
        pattern_id=4,
    ),
    AutotileSpec(
        "paredes",
        "wall",
        (118, 114, 126, 255),
        (68, 64, 76, 255),
        (152, 148, 160, 255),
        pattern_id=0,
    ),
    AutotileSpec(
        "telhados",
        "roof",
        (168, 62, 54, 255),
        (114, 38, 34, 255),
        (204, 96, 86, 255),
        pattern_id=0,
    ),
    AutotileSpec(
        "cercas",
        "fence",
        (156, 108, 62, 255),
        (96, 62, 34, 255),
        (196, 146, 94, 255),
        pattern_id=0,
    ),
    AutotileSpec(
        "trilhos",
        "rail",
        (124, 82, 48, 255),
        (96, 104, 116, 255),
        (188, 196, 208, 255),
        pattern_id=0,
    ),
    AutotileSpec(
        "arvores",
        "vegetation",
        (38, 116, 52, 255),
        (24, 78, 34, 255),
        (76, 164, 78, 255),
        pattern_id=1,
    ),
    AutotileSpec(
        "arbustos",
        "vegetation",
        (52, 136, 60, 255),
        (32, 92, 40, 255),
        (206, 52, 58, 255),
        pattern_id=2,
    ),
    AutotileSpec(
        "flores",
        "vegetation",
        (74, 158, 74, 255),
        (48, 116, 52, 255),
        (242, 208, 64, 255),
        pattern_id=3,
    ),
)


def build_autotile_specs(count: int, seed: int = 42) -> list[AutotileSpec]:
    """Constrói `count` especificações de autotile com alta variedade procedural."""
    if count < 1:
        raise ValueError("autotile_count deve ser >= 1")

    rng = random.Random(seed)
    golden_ratio = 0.6180339887498949
    kinds_cycle = ("terrain", "terrain", "wall", "roof", "fence", "rail", "vegetation", "terrain")
    specs: list[AutotileSpec] = []

    for idx in range(count):
        if idx < len(DEFAULT_AUTOTILE_SPECS):
            base_spec = DEFAULT_AUTOTILE_SPECS[idx]
            if seed == 42:
                specs.append(base_spec)
            else:
                hue_delta = rng.uniform(-0.08, 0.08)
                sat_s = rng.uniform(0.85, 1.15)
                val_s = rng.uniform(0.85, 1.15)
                specs.append(
                    AutotileSpec(
                        name=base_spec.name,
                        kind=base_spec.kind,
                        base_color=_shift_color(base_spec.base_color, hue_delta, sat_s, val_s),
                        border_color=_shift_color(base_spec.border_color, hue_delta, sat_s, val_s),
                        detail_color=_shift_color(base_spec.detail_color, hue_delta, sat_s, val_s),
                        outer_color=(
                            _shift_color(base_spec.outer_color, hue_delta, sat_s, val_s)
                            if base_spec.outer_color is not None
                            else None
                        ),
                        pattern_id=base_spec.pattern_id + (seed % 5),
                    )
                )
        else:
            kind = kinds_cycle[idx % len(kinds_cycle)]
            hue = ((idx * golden_ratio) + rng.uniform(0.0, 0.25)) % 1.0
            sat = rng.uniform(0.28, 0.78)
            val = rng.uniform(0.45, 0.85)
            base_c = _hsv_to_rgba(hue, sat, val)
            border_c = _hsv_to_rgba(hue + 0.02, min(1.0, sat * 1.15), max(0.2, val * 0.68))
            detail_c = _hsv_to_rgba(hue - 0.03, max(0.15, sat * 0.85), min(0.98, val * 1.22))
            outer_c = (
                _hsv_to_rgba(hue + 0.14, max(0.18, sat * 0.75), max(0.3, val * 0.8))
                if kind == "terrain"
                else None
            )
            specs.append(
                AutotileSpec(
                    name=f"{kind}_{idx}",
                    kind=kind,
                    base_color=base_c,
                    border_color=border_c,
                    detail_color=detail_c,
                    outer_color=outer_c,
                    pattern_id=idx,
                )
            )

    return specs


def generate_default_autotile(
    output_path: Path | None = None,
    *,
    autotile_count: int = AUTOTILE_TERRAIN_COUNT,
    seed: int = 42,
) -> Path:
    """Gera a folha dedicada de autotile 32x32 RGBA (12 terrenos verticais por padrão)."""
    specs = build_autotile_specs(autotile_count, seed=seed)

    target = (
        Path(output_path)
        if output_path is not None
        else Path("assets") / "tilesets" / "autotile_padrao.png"
    )
    target.parent.mkdir(parents=True, exist_ok=True)

    buf_w = AUTOTILE_WIDTH
    buf_h = len(specs) * AUTOTILE_BLOCK_ROWS * TILE_SIZE
    pixels = bytearray(buf_w * buf_h * 4)

    for terrain_idx, spec in enumerate(specs):
        for mask in VARIANT_TO_MASK.values():
            col, row = get_autotile_cell_coords(terrain_idx, mask)
            _draw_autotile_by_spec(pixels, col, row, mask, spec, buf_w=buf_w, buf_h=buf_h)

    target.write_bytes(_make_png(buf_w, buf_h, pixels))
    return target


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Processa argumentos de linha de comando do gerador de tileset e autotile."""
    parser = argparse.ArgumentParser(
        description="Gera tileset_padrao.png e autotile_padrao.png em 32x32 RGBA."
    )
    parser.add_argument(
        "--tiles",
        type=int,
        default=COLS * ROWS,
        help="Quantidade de tiles fixos em tileset_padrao.png (padrão: 32).",
    )
    parser.add_argument(
        "--autotiles",
        type=int,
        default=AUTOTILE_TERRAIN_COUNT,
        help=f"Quantidade de blocos verticais em autotile_padrao.png (padrão: {AUTOTILE_TERRAIN_COUNT}).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Semente determinística para geração procedural (padrão: 42).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("assets") / "tilesets",
        help="Diretório de saída dos PNGs gerados (padrão: assets/tilesets).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Ponto de entrada CLI do gerador."""
    args = parse_args(argv)
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    ts_path = generate_default_tileset(
        out_dir / "tileset_padrao.png",
        tile_count=args.tiles,
        seed=args.seed,
    )
    at_path = generate_default_autotile(
        out_dir / "autotile_padrao.png",
        autotile_count=args.autotiles,
        seed=args.seed,
    )

    ts_rows = math.ceil(args.tiles / COLS)
    ts_w = COLS * TILE_SIZE
    ts_h = ts_rows * TILE_SIZE
    at_w = AUTOTILE_WIDTH
    at_h = args.autotiles * AUTOTILE_BLOCK_ROWS * TILE_SIZE

    print(
        f"Tileset gerado: {ts_path} ({ts_w}x{ts_h}px, {args.tiles} tiles em grade {COLS}x{ts_rows})"
    )
    print(
        f"Autotile gerado: {at_path} ({at_w}x{at_h}px, "
        f"{args.autotiles} blocos verticais de {AUTOTILE_COLS}x{AUTOTILE_BLOCK_ROWS} tiles)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
