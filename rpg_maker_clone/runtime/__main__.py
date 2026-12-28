"""Ponto de entrada executável do motor runtime (`python -m runtime`)."""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pygame

from core.map_data import load_map, validate_map_data
from core.tileset import resolve_tileset_path
from core.variables import VariableStore
from runtime.collision import (
    collision_matrix_to_obstacles,
    combine_obstacles,
    move_with_collision,
)
from runtime.events import EventInterpreter
from runtime.loop import FixedTimestepLoop
from runtime.movement import MovementState, read_direction_vector
from runtime.renderer import LayeredRenderer, RenderLayer
from runtime.tileset import RuntimeTileset
from runtime.watchdogs import (
    EventLoopWatchdog,
    RenderFrameWatchdog,
    VariableIntegrityWatchdog,
)


def _load_runtime_map(map_path: Path) -> dict[str, Any]:
    """Carrega o mapa JSON UTF-8 validando contra o schema quando completo."""
    raw = json.loads(Path(map_path).read_text(encoding="utf-8"))
    if "id" in raw and "nome" in raw and len(raw.get("camadas", [])) == 5:
        validate_map_data(raw)
        return load_map(map_path)
    return raw


def _find_spawn_position(map_data: dict[str, Any], tile_size: int) -> tuple[float, float]:
    """Encontra a primeira célula passável para posicionar o jogador."""
    colisao = map_data.get("colisao")
    width = max(1, int(map_data.get("largura", 1)))
    height = max(1, int(map_data.get("altura", 1)))
    if isinstance(colisao, list):
        for y in range(min(height, len(colisao))):
            row = colisao[y]
            if not isinstance(row, list):
                continue
            for x in range(min(width, len(row))):
                if row[x] == 0:
                    return (float(x * tile_size), float(y * tile_size))
    return (0.0, 0.0)


def build_arg_parser() -> argparse.ArgumentParser:
    """Constrói o parser de argumentos de linha de comando do runtime."""
    parser = argparse.ArgumentParser(description="Executa um mapa no runtime pygame-ce.")
    parser.add_argument("--map", required=True, type=Path, help="Caminho para o JSON do mapa.")
    parser.add_argument(
        "--variables",
        required=False,
        type=Path,
        default=None,
        help="Caminho opcional para o JSON de variáveis.",
    )
    parser.add_argument(
        "--max-frames",
        required=False,
        type=int,
        default=None,
        help="Limite opcional de quadros (útil para execução automatizada/headless).",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Inicializa o motor pygame-ce, carrega o mapa/variáveis e roda o loop fixo."""
    args = build_arg_parser().parse_args(argv)
    map_path = Path(args.map)
    if not map_path.is_file():
        print(f"Arquivo de mapa não encontrado: {map_path}", file=sys.stderr)
        return 1

    map_data = _load_runtime_map(map_path)
    if args.variables is not None and Path(args.variables).is_file():
        variables = VariableStore.load(args.variables)
    else:
        variables = VariableStore()

    tile_size = int(map_data.get("tamanho_tile", 32))
    map_width = max(1, int(map_data.get("largura", 16)))
    map_height = max(1, int(map_data.get("altura", 12)))

    win_width = min(1280, max(320, map_width * tile_size))
    win_height = min(720, max(240, map_height * tile_size))

    pygame.init()
    try:
        surface = pygame.display.set_mode((win_width, win_height))
        pygame.display.set_caption(str(map_data.get("nome", "RPG Maker Clone - Runtime")))

        tileset = RuntimeTileset(tile_size=tile_size)
        tileset_path = resolve_tileset_path(map_data.get("tileset_id"))
        if not tileset_path.is_file() and not tileset_path.is_absolute():
            local_candidate = map_path.parent / tileset_path
            if local_candidate.is_file():
                tileset_path = local_candidate
        tileset.load(tileset_path, tile_size=tile_size)

        obstacles = combine_obstacles(
            collision_matrix_obstacles=collision_matrix_to_obstacles(map_data),
        )

        raw_layers = map_data.get("camadas", [])
        render_layers: list[RenderLayer] = []
        layer_grids: dict[int, list[list[int]]] = {}
        for idx, raw_layer in enumerate(raw_layers):
            order = int(raw_layer.get("indice", idx))
            group = raw_layer.get("posicao_vertical", "abaixo_jogador")
            if group not in ("abaixo_jogador", "mesma_altura", "acima_jogador"):
                group = "abaixo_jogador"
            render_layers.append(
                RenderLayer(
                    name=str(raw_layer.get("nome", f"Camada {idx + 1}")),
                    order=order,
                    group=group,
                    visible=bool(raw_layer.get("visivel", True)),
                    opacity=float(raw_layer.get("opacidade", 1.0)),
                )
            )
            layer_grids[order] = raw_layer.get("dados", [])

        spawn_x, spawn_y = _find_spawn_position(map_data, tile_size)
        player = MovementState(x=spawn_x, y=spawn_y)
        player_box = float(max(8, tile_size - 4))
        speed = float(tile_size * 4.5)

        renderer = LayeredRenderer()
        interpreter = EventInterpreter()
        loop_watchdog = EventLoopWatchdog()
        integrity_watchdog = VariableIntegrityWatchdog()
        frame_watchdog = RenderFrameWatchdog()

        eventos: list[dict[str, Any]] = [
            ev for ev in map_data.get("eventos", []) if isinstance(ev, dict)
        ]

        def trigger_nearby_events() -> None:
            px_cell = int((player.x + player_box * 0.5) // tile_size)
            py_cell = int((player.y + player_box * 0.5) // tile_size)
            for ev in eventos:
                pos = ev.get("position")
                if not isinstance(pos, (list, tuple)) or len(pos) < 2:
                    continue
                if abs(int(pos[0]) - px_cell) <= 1 and abs(int(pos[1]) - py_cell) <= 1:
                    interpreter.execute(
                        ev,
                        variables,
                        loop_watchdog=loop_watchdog,
                        integrity_watchdog=integrity_watchdog,
                    )

        def update_game(dt: float) -> None:
            keys = pygame.key.get_pressed()
            dir_x, dir_y = read_direction_vector(
                left=bool(keys[pygame.K_LEFT] or keys[pygame.K_a]),
                right=bool(keys[pygame.K_RIGHT] or keys[pygame.K_d]),
                up=bool(keys[pygame.K_UP] or keys[pygame.K_w]),
                down=bool(keys[pygame.K_DOWN] or keys[pygame.K_s]),
            )
            move_with_collision(
                player,
                width=player_box,
                height=player_box,
                dir_x=dir_x,
                dir_y=dir_y,
                speed=speed,
                dt=dt,
                obstacles=obstacles,
            )
            max_x = max(0.0, map_width * tile_size - player_box)
            max_y = max(0.0, map_height * tile_size - player_box)
            player.x = max(0.0, min(max_x, player.x))
            player.y = max(0.0, min(max_y, player.y))

        def draw_player_and_events(target: pygame.Surface) -> None:
            for ev in eventos:
                pos = ev.get("position")
                if isinstance(pos, (list, tuple)) and len(pos) >= 2:
                    ex = int(pos[0]) * tile_size + 4
                    ey = int(pos[1]) * tile_size + 4
                    pygame.draw.rect(
                        target,
                        (80, 180, 255),
                        pygame.Rect(ex, ey, max(4, tile_size - 8), max(4, tile_size - 8)),
                    )
            pygame.draw.rect(
                target,
                (240, 210, 70),
                pygame.Rect(
                    round(player.x),
                    round(player.y),
                    round(player_box),
                    round(player_box),
                ),
            )

        def draw_single_layer(target: pygame.Surface, layer: RenderLayer) -> None:
            grid = layer_grids.get(layer.order, [])
            renderer.render_tile_grid(target, grid, tileset, opacity=layer.opacity)

        def render_game(target: pygame.Surface) -> None:
            now = time.monotonic()
            frame_watchdog.mark_frame(now)
            target.fill((24, 28, 34))
            renderer.render_frame(
                target,
                render_layers,
                draw_player=draw_player_and_events,
                draw_layer=draw_single_layer,
            )
            pygame.display.flip()

        loop = FixedTimestepLoop(update_fn=update_game, render_fn=render_game)

        def on_event(event: pygame.event.Event) -> None:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    loop.stop()
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    trigger_nearby_events()

        loop.run(surface, on_event=on_event, max_frames=args.max_frames)
    finally:
        pygame.quit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
