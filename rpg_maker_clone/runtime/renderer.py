"""Renderizador com ordenação vertical das 5 camadas em relação ao jogador."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Literal

import pygame

from runtime.tileset import RuntimeTileset

LayerGroup = Literal["abaixo_jogador", "mesma_altura", "acima_jogador"]
DrawLayerCallback = Callable[[pygame.Surface, Any], None]
DrawPlayerCallback = Callable[[pygame.Surface], None]


@dataclass(frozen=True)
class RenderLayer:
    """Representa uma camada renderizável do mapa."""

    name: str
    order: int
    group: LayerGroup
    visible: bool = True
    opacity: float = 1.0
    surface: pygame.Surface | None = None


def partition_layers(
    layers: Sequence[RenderLayer],
) -> tuple[list[RenderLayer], list[RenderLayer]]:
    """Separa e ordena as camadas em ``abaixo_jogador`` e ``acima_jogador``."""
    ordered = sorted(layers, key=lambda layer: layer.order)
    below = [layer for layer in ordered if layer.group == "abaixo_jogador"]
    above = [layer for layer in ordered if layer.group == "acima_jogador"]
    return (below, above)


def partition_layers_by_depth(
    layers: Sequence[RenderLayer],
) -> tuple[list[RenderLayer], list[RenderLayer], list[RenderLayer]]:
    """Separa e ordena as camadas em abaixo, mesma altura e acima do jogador."""
    ordered = sorted(layers, key=lambda layer: layer.order)
    below = [layer for layer in ordered if layer.group == "abaixo_jogador"]
    same = [layer for layer in ordered if layer.group == "mesma_altura"]
    above = [layer for layer in ordered if layer.group == "acima_jogador"]
    return (below, same, above)


class LayeredRenderer:
    """Desenha camadas ``abaixo_jogador``, o jogador e camadas ``acima_jogador``."""

    def render_frame(
        self,
        surface: pygame.Surface,
        layers: Sequence[RenderLayer],
        draw_player: DrawPlayerCallback,
        draw_layer: DrawLayerCallback | None = None,
    ) -> list[str]:
        """Renderiza um quadro completo respeitando ordem, visibilidade e opacidade.

        Retorna a sequência de nomes desenhados (incluindo ``"jogador"``) na ordem
        exata em que foram renderizados.
        """
        below, same, above = partition_layers_by_depth(layers)
        draw_order: list[str] = []

        for layer in below:
            if self._draw_single_layer(surface, layer, draw_layer):
                draw_order.append(layer.name)

        for layer in same:
            if self._draw_single_layer(surface, layer, draw_layer):
                draw_order.append(layer.name)

        draw_player(surface)
        draw_order.append("jogador")

        for layer in above:
            if self._draw_single_layer(surface, layer, draw_layer):
                draw_order.append(layer.name)

        return draw_order

    @staticmethod
    def render_tile_grid(
        target: pygame.Surface,
        grid: Sequence[Sequence[int]],
        tileset: RuntimeTileset,
        opacity: float = 1.0,
    ) -> None:
        """Desenha uma matriz de ``tile_id`` usando o ``RuntimeTileset`` fornecido."""
        clamped_opacity = max(0.0, min(1.0, opacity))
        if clamped_opacity == 0.0:
            return
        ts = tileset.tile_size
        alpha = round(clamped_opacity * 255)
        for y, row in enumerate(grid):
            for x, tile_id in enumerate(row):
                if tile_id < 0:
                    continue
                tile_surface = tileset.get_tile_surface(tile_id)
                if clamped_opacity < 1.0:
                    tile_surface = tile_surface.copy()
                    tile_surface.set_alpha(alpha)
                target.blit(tile_surface, (x * ts, y * ts))

    @staticmethod
    def _draw_single_layer(
        target: pygame.Surface,
        layer: RenderLayer,
        draw_layer: DrawLayerCallback | None,
    ) -> bool:
        """Renderiza uma camada se estiver visível e com opacidade > 0."""
        clamped_opacity = max(0.0, min(1.0, layer.opacity))
        if not layer.visible or clamped_opacity == 0.0:
            return False

        if draw_layer is not None:
            draw_layer(target, layer)
            return True

        if layer.surface is not None:
            layer_surface = layer.surface
            if clamped_opacity < 1.0:
                layer_surface = layer_surface.copy()
                layer_surface.set_alpha(round(clamped_opacity * 255))
            target.blit(layer_surface, (0, 0))
            return True

        return False
