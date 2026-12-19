"""Testes de integração headless do runtime de navegação."""

from __future__ import annotations

import math
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame
import pytest

from runtime.collision import AABB, combine_obstacles, move_with_collision
from runtime.loop import FixedTimestepLoop
from runtime.movement import MovementState, apply_movement, direction_from_keys
from runtime.renderer import LayeredRenderer, RenderLayer


@pytest.fixture(autouse=True)
def _pygame_session() -> None:
    """Garante inicialização headless do pygame durante os testes."""
    pygame.init()
    yield
    pygame.quit()


def test_fixed_timestep_deterministic_advance() -> None:
    """WHEN o loop recebe dt acumulado múltiplo, THEN update usa o passo fixo constante."""
    dts: list[float] = []
    loop = FixedTimestepLoop(update_fn=dts.append, fixed_dt=1.0 / 60.0)

    steps = loop.advance(3.0 / 60.0)

    assert steps == 3
    assert loop.step_count == 3
    assert len(dts) == 3
    assert all(math.isclose(dt, 1.0 / 60.0, rel_tol=1e-9) for dt in dts)


def test_diagonal_movement_distance_matches_orthogonal() -> None:
    """WHEN jogador segura direita+baixo vs. apenas direita, THEN distância euclidiana coincide."""
    speed = 120.0
    fixed_dt = 1.0 / 60.0
    frames = 30

    ortho_state = MovementState(x=0.0, y=0.0)
    ortho_keys = {pygame.K_RIGHT: True}
    ortho_loop = FixedTimestepLoop(
        update_fn=lambda dt: apply_movement(
            ortho_state,
            *direction_from_keys(
                ortho_keys,
                left_key=pygame.K_LEFT,
                right_key=pygame.K_RIGHT,
                up_key=pygame.K_UP,
                down_key=pygame.K_DOWN,
            ),
            speed=speed,
            dt=dt,
        ),
        fixed_dt=fixed_dt,
    )

    diag_state = MovementState(x=0.0, y=0.0)
    diag_keys = {pygame.K_RIGHT: True, pygame.K_DOWN: True}
    diag_loop = FixedTimestepLoop(
        update_fn=lambda dt: apply_movement(
            diag_state,
            *direction_from_keys(
                diag_keys,
                left_key=pygame.K_LEFT,
                right_key=pygame.K_RIGHT,
                up_key=pygame.K_UP,
                down_key=pygame.K_DOWN,
            ),
            speed=speed,
            dt=dt,
        ),
        fixed_dt=fixed_dt,
    )

    for _ in range(frames):
        ortho_loop.advance(fixed_dt)
        diag_loop.advance(fixed_dt)

    ortho_distance = math.hypot(ortho_state.x, ortho_state.y)
    diag_distance = math.hypot(diag_state.x, diag_state.y)

    assert ortho_distance > 0.0
    assert math.isclose(diag_distance, ortho_distance, rel_tol=1e-9, abs_tol=1e-9)


def test_collision_blocks_solid_tile_without_tunneling() -> None:
    """WHEN jogador se move em alta velocidade contra tile sólido, THEN para no limite da AABB."""
    player = MovementState(x=0.0, y=0.0)
    player_w, player_h = 32.0, 32.0
    solid_tile = AABB(x=64.0, y=0.0, width=32.0, height=32.0)
    obstacles = combine_obstacles(solid_tiles=[solid_tile])

    move_with_collision(
        player,
        player_w,
        player_h,
        dir_x=1.0,
        dir_y=0.0,
        speed=1000.0,
        dt=1.0,
        obstacles=obstacles,
    )

    assert math.isclose(player.x + player_w, solid_tile.left, abs_tol=1e-9)
    assert math.isclose(player.y, 0.0, abs_tol=1e-9)
    assert player.vx == 0.0


def test_collision_blocks_blocking_event_and_slides_on_other_axis() -> None:
    """WHEN jogador colide diagonalmente com evento bloqueante, THEN para em X e desliza em Y."""
    player = MovementState(x=0.0, y=0.0)
    player_w, player_h = 32.0, 32.0
    blocking_event = AABB(x=40.0, y=0.0, width=32.0, height=64.0)
    obstacles = combine_obstacles(blocking_events=[blocking_event])

    move_with_collision(
        player,
        player_w,
        player_h,
        dir_x=1.0,
        dir_y=1.0,
        speed=100.0,
        dt=0.5,
        obstacles=obstacles,
    )

    assert math.isclose(player.x + player_w, blocking_event.left, abs_tol=1e-9)
    assert player.y > 0.0


def test_renderer_layer_ordering_visibility_and_opacity() -> None:
    """WHEN renderiza 5 camadas e jogador, THEN respeita ordem, visibilidade e opacidade."""
    target = pygame.Surface((64, 64), pygame.SRCALPHA)
    renderer = LayeredRenderer()

    def make_layer_surface(color: tuple[int, int, int, int]) -> pygame.Surface:
        surf = pygame.Surface((64, 64), pygame.SRCALPHA)
        surf.fill(color)
        return surf

    layers = [
        RenderLayer(
            name="topo",
            order=4,
            group="acima_jogador",
            surface=make_layer_surface((255, 0, 0, 255)),
        ),
        RenderLayer(
            name="chao",
            order=0,
            group="abaixo_jogador",
            surface=make_layer_surface((0, 255, 0, 255)),
        ),
        RenderLayer(
            name="oculta",
            order=1,
            group="abaixo_jogador",
            visible=False,
            surface=make_layer_surface((0, 0, 255, 255)),
        ),
        RenderLayer(
            name="transparente",
            order=2,
            group="abaixo_jogador",
            opacity=0.0,
            surface=make_layer_surface((255, 255, 0, 255)),
        ),
        RenderLayer(
            name="copa",
            order=3,
            group="acima_jogador",
            opacity=0.5,
            surface=make_layer_surface((255, 255, 255, 255)),
        ),
    ]

    draw_order = renderer.render_frame(
        target,
        layers,
        draw_player=lambda surf: surf.fill((10, 20, 30, 255)),
    )

    assert draw_order == ["chao", "jogador", "copa", "topo"]
