"""Testes de integração headless para colisão direcional no runtime."""

from __future__ import annotations

from pathlib import Path

from core.collision import (
    BLOCK_LEFT,
    BLOCK_UP,
    COLLISION_BLOCK_ALL,
    FLAG_DIRECTIONAL,
    LVL_0,
    LVL_BLK,
)
from core.map_data import create_map, save_map
from runtime.__main__ import _find_spawn_position
from runtime.__main__ import main as runtime_main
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


def test_find_spawn_position_accepts_lvl0_and_partial_directional_skips_blocked() -> None:
    map_lvl0 = create_map("m_spawn1", "Spawn LVL0", 4, 2, tamanho_tile=32)
    map_lvl0["colisao"][0][0] = COLLISION_BLOCK_ALL
    map_lvl0["colisao"][0][1] = LVL_BLK
    map_lvl0["colisao"][0][2] = LVL_0
    assert _find_spawn_position(map_lvl0, 32) == (64.0, 0.0)

    map_dir = create_map("m_spawn2", "Spawn Dir", 4, 2, tamanho_tile=32)
    map_dir["colisao"][0][0] = COLLISION_BLOCK_ALL
    map_dir["colisao"][0][1] = FLAG_DIRECTIONAL | BLOCK_UP
    assert _find_spawn_position(map_dir, 32) == (32.0, 0.0)


def test_runtime_cli_main_runs_with_directional_collision_and_lvl0_spawn(
    tmp_path: Path,
    monkeypatch,
) -> None:
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    map_data = create_map("m_cli_dir", "CLI Direcional", 5, 4, tamanho_tile=32)
    map_data["colisao"][0][0] = LVL_BLK
    map_data["colisao"][0][1] = LVL_0
    map_data["colisao"][0][2] = FLAG_DIRECTIONAL | BLOCK_LEFT
    map_path = save_map(map_data, tmp_path / "directional_map.json")

    exit_code = runtime_main(["--map", str(map_path), "--max-frames", "3"])
    assert exit_code == 0
