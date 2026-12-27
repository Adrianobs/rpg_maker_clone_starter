"""Testes de integração headless para carregamento e renderização de tileset PNG no runtime."""

from __future__ import annotations

import os
from pathlib import Path

import pygame

from runtime.renderer import LayeredRenderer, RenderLayer
from runtime.tileset import RuntimeTileset


def test_runtime_tileset_carrega_png_e_renderiza_camadas(tmp_path: Path) -> None:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()
    try:
        png_path = Path("assets") / "tilesets" / "tileset_padrao.png"
        tileset = RuntimeTileset(tile_size=32)
        assert tileset.load(png_path) is True
        assert tileset.is_fallback is False
        assert tileset.spec is not None
        assert tileset.spec.cols == 8

        tile_surf = tileset.get_tile_surface(0)
        assert tile_surf.get_size() == (32, 32)

        target = pygame.Surface((128, 128))
        renderer = LayeredRenderer()
        grid = [[0, 1], [2, -1]]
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
        tileset = RuntimeTileset(tile_size=32)
        assert tileset.load(missing) is False
        assert tileset.is_fallback is True
        fallback_surf = tileset.get_tile_surface(3)
        assert fallback_surf.get_size() == (32, 32)
    finally:
        pygame.quit()
