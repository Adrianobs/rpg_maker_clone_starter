"""Carregamento e fatiamento de tilesets e autotiles PNG RGBA no runtime com pygame-ce."""

from __future__ import annotations

from pathlib import Path

import pygame

from core.autotile import (
    AUTOTILE_BLOCK_ROWS,
    AUTOTILE_COLS,
    LEGACY_AUTOTILE_BLOCK_ROWS,
    get_autotile_cell_coords,
    get_autotile_mask,
    get_terrain_index,
    is_autotile_id,
)
from core.map_data import DEFAULT_TILE_SIZE
from core.tileset import (
    TilesetSpec,
    get_tile_rect,
    resolve_png_path,
    validate_tileset_dimensions,
)

ROOT_DIR = Path(__file__).resolve().parent.parent


class RuntimeTileset:
    """Mantém as superfícies fatiadas de tileset e autotile PNG com fallback seguro."""

    def __init__(self, tile_size: int = DEFAULT_TILE_SIZE) -> None:
        self.tile_size = tile_size
        self.spec: TilesetSpec | None = None
        self.surface: pygame.Surface | None = None
        self.is_fallback: bool = True
        self.autotile_spec: TilesetSpec | None = None
        self.autotile_surface: pygame.Surface | None = None
        self.autotile_is_fallback: bool = True
        self._tile_cache: dict[int, pygame.Surface] = {}
        self._autotile_cache: dict[int, pygame.Surface] = {}
        self._fallback_cache: dict[int, pygame.Surface] = {}

    @staticmethod
    def _resolve_path(path: Path | str | None) -> Path | None:
        if path is None or not str(path).strip():
            return None
        resolved = resolve_png_path(path, base_dir=ROOT_DIR)
        return resolved if resolved.is_file() else None

    @staticmethod
    def _load_rgba_surface(file_path: Path) -> pygame.Surface | None:
        try:
            loaded = pygame.image.load(str(file_path))
        except pygame.error:
            return None
        w, h = loaded.get_size()
        rgba = pygame.Surface((w, h), pygame.SRCALPHA)
        rgba.blit(loaded, (0, 0))
        return rgba

    def load(self, path: Path | str | None, tile_size: int | None = None) -> bool:
        """Carrega o PNG indicado preservando canal alfa RGBA."""
        if tile_size is not None:
            self.tile_size = tile_size
        self._tile_cache.clear()
        self.spec = None
        self.surface = None
        self.is_fallback = True

        file_path = self._resolve_path(path)
        if file_path is None:
            return False

        loaded = self._load_rgba_surface(file_path)
        if loaded is None:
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

    def load_autotile(self, path: Path | str | None, tile_size: int | None = None) -> bool:
        """Carrega a folha vertical de autotile (largura = 4 tiles) preservando RGBA."""
        if tile_size is not None:
            self.tile_size = tile_size
        self._autotile_cache.clear()
        self.autotile_spec = None
        self.autotile_surface = None
        self.autotile_is_fallback = True
        self.autotile_is_legacy_16 = False

        file_path = self._resolve_path(path)
        if file_path is None:
            return False

        loaded = self._load_rgba_surface(file_path)
        if loaded is None:
            return False

        width, height = loaded.get_size()
        try:
            spec = validate_tileset_dimensions(width, height, self.tile_size)
        except ValueError:
            return False
        if spec.cols != AUTOTILE_COLS:
            return False
        if spec.rows >= AUTOTILE_BLOCK_ROWS and spec.rows % AUTOTILE_BLOCK_ROWS == 0:
            self.autotile_is_legacy_16 = False
        elif (
            spec.rows >= LEGACY_AUTOTILE_BLOCK_ROWS
            and spec.rows % LEGACY_AUTOTILE_BLOCK_ROWS == 0
        ):
            self.autotile_is_legacy_16 = True
        else:
            return False

        self.autotile_surface = loaded
        self.autotile_spec = spec
        self.autotile_is_fallback = False
        return True

    def _get_fallback_surface(self, tile_id: int) -> pygame.Surface:
        fallback = self._fallback_cache.get(tile_id)
        if fallback is None:
            fallback = pygame.Surface((self.tile_size, self.tile_size), pygame.SRCALPHA)
            base = (tile_id * 47) % 256
            fallback.fill((base, (base + 85) % 256, (base + 170) % 256, 255))
            self._fallback_cache[tile_id] = fallback
        return fallback

    def get_tile_surface(self, tile_id: int) -> pygame.Surface:
        """Retorna a ``pygame.Surface`` RGBA do tile/autotile ou um placeholder seguro."""
        if is_autotile_id(tile_id):
            if self.autotile_surface is not None and self.autotile_spec is not None:
                cached = self._autotile_cache.get(tile_id)
                if cached is not None:
                    return cached
                t_idx = get_terrain_index(tile_id)
                mask = get_autotile_mask(tile_id)
                if t_idx is not None and mask is not None:
                    col, row = get_autotile_cell_coords(
                        t_idx, mask, legacy_16=self.autotile_is_legacy_16
                    )
                    if 0 <= col < self.autotile_spec.cols and 0 <= row < self.autotile_spec.rows:
                        ts = self.tile_size
                        sub = pygame.Surface((ts, ts), pygame.SRCALPHA)
                        sub.blit(
                            self.autotile_surface,
                            (0, 0),
                            pygame.Rect(col * ts, row * ts, ts, ts),
                        )
                        self._autotile_cache[tile_id] = sub
                        return sub
            return self._get_fallback_surface(tile_id)

        if (
            self.surface is not None
            and self.spec is not None
            and 0 <= tile_id < self.spec.total_tiles
        ):
            cached = self._tile_cache.get(tile_id)
            if cached is not None:
                return cached
            rect = get_tile_rect(tile_id, self.spec)
            sub = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
            sub.blit(
                self.surface,
                (0, 0),
                pygame.Rect(rect.x, rect.y, rect.width, rect.height),
            )
            self._tile_cache[tile_id] = sub
            return sub

        return self._get_fallback_surface(tile_id)
