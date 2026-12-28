"""Carregamento e fatiamento de tilesets PNG no runtime com pygame-ce."""

from __future__ import annotations

from pathlib import Path

import pygame

from core.tileset import (
    TilesetSpec,
    get_tile_rect,
    validate_tileset_dimensions,
)

ROOT_DIR = Path(__file__).resolve().parent.parent


class RuntimeTileset:
    """Mantém as superfícies fatiadas de um tileset PNG com fallback seguro."""

    def __init__(self, tile_size: int = 32) -> None:
        self.tile_size = tile_size
        self.spec: TilesetSpec | None = None
        self.surface: pygame.Surface | None = None
        self.is_fallback: bool = True
        self._tile_cache: dict[int, pygame.Surface] = {}
        self._fallback_cache: dict[int, pygame.Surface] = {}

    def load(self, path: Path | str | None, tile_size: int | None = None) -> bool:
        """Carrega o PNG indicado em modo compatível com ``SDL_VIDEODRIVER=dummy``."""
        if tile_size is not None:
            self.tile_size = tile_size
        self._tile_cache.clear()
        self.spec = None
        self.surface = None
        self.is_fallback = True

        if path is None:
            return False
        file_path = Path(path)
        if not file_path.is_file() and not file_path.is_absolute():
            repo_candidate = ROOT_DIR / file_path
            if repo_candidate.is_file():
                file_path = repo_candidate
        if not file_path.is_file():
            return False

        try:
            loaded = pygame.image.load(str(file_path))
        except pygame.error:
            return False

        width, height = loaded.get_size()
        try:
            spec = validate_tileset_dimensions(width, height, self.tile_size)
        except ValueError:
            return False

        self.surface = loaded
        self.spec = spec
        self.is_fallback = False
        return True

    def get_tile_surface(self, tile_id: int) -> pygame.Surface:
        """Retorna a ``pygame.Surface`` do tile fatiado ou um placeholder sólido em fallback."""
        if (
            self.surface is not None
            and self.spec is not None
            and 0 <= tile_id < self.spec.total_tiles
        ):
            cached = self._tile_cache.get(tile_id)
            if cached is not None:
                return cached
            rect = get_tile_rect(tile_id, self.spec)
            sub = self.surface.subsurface(
                pygame.Rect(rect.x, rect.y, rect.width, rect.height)
            ).copy()
            self._tile_cache[tile_id] = sub
            return sub

        fallback = self._fallback_cache.get(tile_id)
        if fallback is None:
            fallback = pygame.Surface((self.tile_size, self.tile_size))
            base = (tile_id * 47) % 256
            fallback.fill((base, (base + 85) % 256, (base + 170) % 256))
            self._fallback_cache[tile_id] = fallback
        return fallback
