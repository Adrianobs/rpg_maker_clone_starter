"""Testes de integração headless para colisão direcional no runtime."""

from __future__ import annotations

from core.collision import (
    BLOCK_LEFT,
    BLOCK_UP,
    COLLISION_BLOCK_ALL,
    FLAG_DIRECTIONAL,
    LVL_BLK,
)
from core.map_data import create_map
from runtime.collision import collision_matrix_to_obstacles, move_with_map_collision
from runtime.movement import MovementState


def test_legacy_full_block_and_lvl_blk_generate_obstacles() -> None:
    map_data = create_map("m_rt1", "RT", 4, 4, tamanho_tile=32)
    map_data["colisao"][0][1] = COLLISION_BLOCK_ALL
    map_data["colisao"][1][1] = LVL_BLK

    obstacles = collision_matrix_to_obstacles(map_data)
    assert len(obstacles) == 2

    state = MovementState(x=0.0, y=0.0)
    move_with_map_collision(state, 24.0, 24.0, 1.0, 0.0, 200.0, 0.5, map_data)
    assert state.x <= 8.0


def test_directional_collision_blocks_only_forbidden_direction() -> None:
    map_data = create_map("m_rt2", "RT Dir", 5, 5, tamanho_tile=32)
    # Célula (1, 0) bloqueia entrada pela esquerda (movendo para a direita saindo de (0, 0))
    map_data["colisao"][0][1] = FLAG_DIRECTIONAL | BLOCK_LEFT

    state_blocked = MovementState(x=10.0, y=4.0)
    dx, _ = move_with_map_collision(
        state_blocked, 20.0, 20.0, 1.0, 0.0, 100.0, 0.2, map_data
    )
    assert dx == 0.0
    assert state_blocked.x == 10.0

    # Movimento para baixo na mesma célula inicial deve ser permitido
    state_free = MovementState(x=10.0, y=4.0)
    _, dy = move_with_map_collision(
        state_free, 20.0, 20.0, 0.0, 1.0, 100.0, 0.2, map_data
    )
    assert dy > 0.0

    # Célula (0, 2) bloqueia entrada por cima; saindo de (0, 1) para baixo deve bloquear
    map_data["colisao"][2][0] = FLAG_DIRECTIONAL | BLOCK_UP
    state_down_blocked = MovementState(x=4.0, y=40.0)
    _, dy2 = move_with_map_collision(
        state_down_blocked, 20.0, 20.0, 0.0, 1.0, 100.0, 0.2, map_data
    )
    assert dy2 == 0.0
