"""Testes de integração headless para carregamento e renderização de tileset PNG no runtime."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pygame

from core.autotile import (
    AUTOTILE_ID_BASE,
    BIT_EAST,
    BIT_NORTH,
    BIT_SOUTH,
    BIT_WEST,
    make_autotile_id,
)
from core.map_data import DEFAULT_TILE_SIZE, create_map, save_map
from core.variables import VariableStore
from runtime.renderer import LayeredRenderer, RenderLayer
from runtime.tileset import RuntimeTileset


def test_runtime_tileset_carrega_png_e_renderiza_camadas(tmp_path: Path) -> None:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()
    try:
        png_path = Path("assets") / "tilesets" / "tileset_padrao.png"
        tileset = RuntimeTileset(tile_size=DEFAULT_TILE_SIZE)
        assert tileset.load(png_path) is True
        assert tileset.is_fallback is False
        assert tileset.spec is not None
        assert tileset.spec.cols == 8

        tile_surf = tileset.get_tile_surface(0)
        assert tile_surf.get_size() == (32, 32)

        autotile_path = Path("assets") / "tilesets" / "autotile_padrao.png"
        assert tileset.load_autotile(autotile_path) is True
        assert tileset.autotile_is_fallback is False
        auto_surf = tileset.get_tile_surface(make_autotile_id(0, 0))
        assert auto_surf.get_size() == (32, 32)
        # Terreno base (grama) possui borda complementar sem alpha == 0
        assert auto_surf.get_at((0, 0)).a == 255
        # Elemento de sobreposição (árvores, índice 9) preserva transparência RGBA real
        overlay_surf = tileset.get_tile_surface(make_autotile_id(9, 0))
        assert overlay_surf.get_at((0, 0)).a == 0

        target = pygame.Surface((128, 128), pygame.SRCALPHA)
        renderer = LayeredRenderer()
        grid = [[0, make_autotile_id(1, 0)], [2, -1]]
        layers = [
            RenderLayer(name="chao", order=0, group="abaixo_jogador"),
            RenderLayer(name="copa", order=1, group="acima_jogador"),
        ]
        order = renderer.render_frame(
            target,
            layers,
            draw_player=lambda s: s.fill((255, 0, 0), pygame.Rect(0, 0, 32, 32)),
            draw_layer=lambda s, layer: renderer.render_tile_grid(
                s,
                grid,
                tileset,
                opacity=layer.opacity,
            ),
        )
        assert order == ["chao", "jogador", "copa"]
    finally:
        pygame.quit()


def test_runtime_tileset_fallback_sem_arquivo(tmp_path: Path) -> None:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()
    try:
        missing = tmp_path / "nao_existe.png"
        tileset = RuntimeTileset(tile_size=DEFAULT_TILE_SIZE)
        assert tileset.load(missing) is False
        assert tileset.is_fallback is True
        assert tileset.load_autotile(missing) is False
        assert tileset.autotile_is_fallback is True
        fallback_surf = tileset.get_tile_surface(3)
        assert fallback_surf.get_size() == (32, 32)
        auto_fallback = tileset.get_tile_surface(make_autotile_id(0, 0))
        assert auto_fallback.get_size() == (32, 32)
    finally:
        pygame.quit()


def test_runtime_cli_module_executes_saved_map_headless(tmp_path: Path) -> None:
    """WHEN python -m runtime é executado em modo headless, THEN roda quadros e retorna 0."""
    mapa = create_map("cli_01", "Mapa CLI Headless", largura=8, altura=6)
    mapa["camadas"][0]["dados"][0][0] = 0
    mapa["camadas"][2]["dados"][1][1] = 3
    mapa["colisao"][2][2] = 1
    mapa["eventos"] = [
        {
            "id": "npc_1",
            "position": [1, 0],
            "pages": [{"condition": None, "commands": [{"type": "wait", "seconds": 0.1}]}],
        }
    ]
    map_path = save_map(mapa, tmp_path / "map.json")

    store = VariableStore()
    store.create("ouro", "int", 15)
    vars_path = store.save(tmp_path / "variables.json")

    env = os.environ.copy()
    env["SDL_VIDEODRIVER"] = "dummy"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "runtime",
            "--map",
            str(map_path),
            "--variables",
            str(vars_path),
            "--max-frames",
            "3",
        ],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr


def test_runtime_tileset_rejects_autotile_rows_not_multiple_of_block(tmp_path: Path) -> None:
    """load_autotile deve rejeitar folhas cuja altura não seja múltiplo positivo de 4 linhas."""
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()
    try:
        tileset = RuntimeTileset(tile_size=DEFAULT_TILE_SIZE)

        too_short = tmp_path / "autotile_curto.png"
        pygame.image.save(pygame.Surface((128, 64), pygame.SRCALPHA), str(too_short))
        assert tileset.load_autotile(too_short) is False
        assert tileset.autotile_is_fallback is True

        not_multiple = tmp_path / "autotile_5_linhas.png"
        pygame.image.save(pygame.Surface((128, 160), pygame.SRCALPHA), str(not_multiple))
        assert tileset.load_autotile(not_multiple) is False
        assert tileset.autotile_is_fallback is True
    finally:
        pygame.quit()


def test_runtime_cli_executes_32x32_map_with_tileset_and_autotile_rgba(tmp_path: Path) -> None:
    """CLI `python -m runtime` carrega tileset_path e autotile_path 32x32 RGBA com autotiles."""
    tileset_path = (Path("assets") / "tilesets" / "tileset_padrao.png").resolve()
    autotile_path = (Path("assets") / "tilesets" / "autotile_padrao.png").resolve()

    mapa = create_map(
        "cli_32_rgba",
        "Mapa 32x32 Autotile RGBA",
        largura=6,
        altura=5,
        tileset_path=str(tileset_path),
        autotile_path=str(autotile_path),
    )
    assert mapa["tamanho_tile"] == 32

    # Camada 0: pisos comuns + autotiles de múltiplos terrenos (tile_id >= AUTOTILE_ID_BASE)
    mapa["camadas"][0]["dados"][0][0] = 0
    mapa["camadas"][0]["dados"][0][1] = make_autotile_id(0, BIT_EAST)
    mapa["camadas"][0]["dados"][0][2] = make_autotile_id(0, BIT_WEST)
    mapa["camadas"][0]["dados"][1][1] = make_autotile_id(1, BIT_SOUTH)
    mapa["camadas"][0]["dados"][2][1] = make_autotile_id(1, BIT_NORTH)
    assert mapa["camadas"][0]["dados"][0][1] >= AUTOTILE_ID_BASE
    # Camada 3 (acima do jogador): elementos de sobreposição RGBA das linhas 1-3
    mapa["camadas"][3]["dados"][0][0] = 8
    mapa["camadas"][3]["dados"][0][1] = 19
    mapa["camadas"][3]["dados"][1][1] = 25

    map_path = save_map(mapa, tmp_path / "map_32_rgba.json")

    env = os.environ.copy()
    env["SDL_VIDEODRIVER"] = "dummy"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "runtime",
            "--map",
            str(map_path),
            "--max-frames",
            "3",
        ],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr


def test_runtime_cli_missing_autotile_path_uses_safe_fallback(tmp_path: Path) -> None:
    """CLI `python -m runtime` com autotile_path inexistente aplica fallback seguro e retorna 0."""
    tileset_path = (Path("assets") / "tilesets" / "tileset_padrao.png").resolve()
    missing_autotile = tmp_path / "autotile_nao_existe.png"

    mapa = create_map(
        "cli_missing_at",
        "Mapa Autotile Ausente",
        largura=5,
        altura=4,
        tileset_path=str(tileset_path),
        autotile_path=str(missing_autotile),
    )
    mapa["camadas"][0]["dados"][0][0] = 0
    mapa["camadas"][0]["dados"][1][1] = make_autotile_id(0, 0)
    mapa["camadas"][0]["dados"][1][2] = make_autotile_id(2, BIT_EAST | BIT_WEST)

    map_path = save_map(mapa, tmp_path / "map_missing_autotile.json")

    env = os.environ.copy()
    env["SDL_VIDEODRIVER"] = "dummy"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "runtime",
            "--map",
            str(map_path),
            "--max-frames",
            "3",
        ],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
