"""Testes unitários para schema, helpers de bitmask direcional e resize_map."""

from __future__ import annotations

from core.collision import (
    BLOCK_DOWN,
    BLOCK_LEFT,
    BLOCK_RIGHT,
    BLOCK_UP,
    COLLISION_BLOCK_ALL,
    COLLISION_FREE,
    FLAG_DIRECTIONAL,
    LVL_0,
    LVL_1,
    LVL_BLK,
    decode_collision,
    encode_directional,
    get_level,
    is_direction_blocked,
    is_directional,
    is_full_block,
    is_passable_for_spawn,
)
from core.map_data import create_map, resize_map, validate_map_data


def test_legacy_values_zero_and_one_compatibility() -> None:
    map_data = create_map("m1", "Mapa Legado", 4, 3)
    map_data["colisao"][0][0] = COLLISION_FREE
    map_data["colisao"][0][1] = COLLISION_BLOCK_ALL
    validate_map_data(map_data)

    for d in ("cima", "baixo", "esquerda", "direita"):
        assert is_direction_blocked(COLLISION_FREE, d) is False
        assert is_direction_blocked(COLLISION_BLOCK_ALL, d) is True
    assert is_full_block(COLLISION_BLOCK_ALL) is True
    assert is_full_block(LVL_BLK) is True
    assert is_full_block(COLLISION_FREE) is False


def test_directional_encoding_and_decoding() -> None:
    code = encode_directional(up=True, left=True)
    assert code == (FLAG_DIRECTIONAL | BLOCK_UP | BLOCK_LEFT)
    assert is_directional(code) is True
    assert is_direction_blocked(code, "cima") is True
    assert is_direction_blocked(code, "esquerda") is True
    assert is_direction_blocked(code, "baixo") is False
    assert is_direction_blocked(code, "direita") is False
    assert decode_collision(code) == {
        "cima": True,
        "baixo": False,
        "esquerda": True,
        "direita": False,
    }


def test_levels_are_recognized() -> None:
    assert get_level(LVL_0) == LVL_0
    assert get_level(LVL_1) == LVL_1
    assert get_level(LVL_BLK) == LVL_BLK
    assert get_level(COLLISION_FREE) is None
    assert get_level(FLAG_DIRECTIONAL | BLOCK_DOWN | BLOCK_RIGHT) is None


def test_resize_map_preserves_directional_and_level_codes() -> None:
    map_data = create_map("m2", "Mapa Direcional", 4, 4)
    map_data["colisao"][0][0] = FLAG_DIRECTIONAL | BLOCK_UP
    map_data["colisao"][1][1] = LVL_1
    map_data["colisao"][2][2] = LVL_BLK
    map_data["colisao"][3][3] = FLAG_DIRECTIONAL | BLOCK_RIGHT

    expanded = resize_map(map_data, 6, 5)
    validate_map_data(expanded)
    assert expanded["colisao"][0][0] == (FLAG_DIRECTIONAL | BLOCK_UP)
    assert expanded["colisao"][1][1] == LVL_1
    assert expanded["colisao"][2][2] == LVL_BLK
    assert expanded["colisao"][3][3] == (FLAG_DIRECTIONAL | BLOCK_RIGHT)
    assert expanded["colisao"][4][5] == COLLISION_FREE

    shrunk = resize_map(expanded, 3, 3)
    validate_map_data(shrunk)
    assert shrunk["colisao"][0][0] == (FLAG_DIRECTIONAL | BLOCK_UP)
    assert shrunk["colisao"][1][1] == LVL_1
    assert shrunk["colisao"][2][2] == LVL_BLK


def test_is_passable_for_spawn_accepts_free_and_partial_rejects_blocked() -> None:
    assert is_passable_for_spawn(COLLISION_FREE) is True
    assert is_passable_for_spawn(LVL_0) is True
    assert is_passable_for_spawn(LVL_1) is True
    assert is_passable_for_spawn(FLAG_DIRECTIONAL | BLOCK_UP) is True
    assert is_passable_for_spawn(FLAG_DIRECTIONAL | BLOCK_LEFT | BLOCK_RIGHT) is True

    assert is_passable_for_spawn(COLLISION_BLOCK_ALL) is False
    assert is_passable_for_spawn(LVL_BLK) is False
    assert (
        is_passable_for_spawn(
            FLAG_DIRECTIONAL | BLOCK_UP | BLOCK_DOWN | BLOCK_LEFT | BLOCK_RIGHT
        )
        is False
    )
