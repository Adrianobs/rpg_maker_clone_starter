"""Lógica pura de validação, fatiamento e resolução de tilesets PNG."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DEFAULT_TILESET_DIR = Path("assets") / "tilesets"
DEFAULT_TILESET_ID = "tileset_padrao"
DEFAULT_AUTOTILE_ID = "autotile_padrao"
DEFAULT_AUTOTILE_PATH = DEFAULT_TILESET_DIR / f"{DEFAULT_AUTOTILE_ID}.png"


@dataclass(frozen=True)
class TilesetSpec:
    """Metadados imutáveis de grade de um tileset."""

    width: int
    height: int
    tile_size: int
    cols: int
    rows: int

    @property
    def total_tiles(self) -> int:
        """Retorna a quantidade total de tiles disponíveis na grade."""
        return self.cols * self.rows


@dataclass(frozen=True)
class TileRect:
    """Retângulo de recorte de um tile em coordenadas de pixel."""

    x: int
    y: int
    width: int
    height: int


def validate_tileset_dimensions(width: int, height: int, tile_size: int) -> TilesetSpec:
    """Valida que largura e altura são positivas e múltiplas de ``tile_size``."""
    if tile_size <= 0:
        raise ValueError(f"tamanho_tile deve ser > 0, recebido: {tile_size}")
    if width <= 0 or height <= 0:
        raise ValueError(
            f"Dimensões do tileset devem ser positivas, recebido: {width}x{height}"
        )
    if width % tile_size != 0 or height % tile_size != 0:
        raise ValueError(
            f"Dimensões {width}x{height} devem ser múltiplas de tamanho_tile ({tile_size})"
        )
    return TilesetSpec(
        width=width,
        height=height,
        tile_size=tile_size,
        cols=width // tile_size,
        rows=height // tile_size,
    )


def get_tile_rect(tile_id: int, spec: TilesetSpec) -> TileRect:
    """Calcula o recorte de um ``tile_id`` usando ``col = tile_id % cols``, ``row = tile_id // cols``."""
    if tile_id < 0 or tile_id >= spec.total_tiles:
        raise ValueError(
            f"tile_id fora do intervalo [0, {spec.total_tiles - 1}]: {tile_id}"
        )
    col = tile_id % spec.cols
    row = tile_id // spec.cols
    return TileRect(
        x=col * spec.tile_size,
        y=row * spec.tile_size,
        width=spec.tile_size,
        height=spec.tile_size,
    )


def resolve_tileset_path(
    tileset_id: str | None,
    base_dir: Path | str | None = None,
) -> Path:
    """Resolve o caminho ``assets/tilesets/<tileset_id>.png`` usando ``pathlib.Path``."""
    raw = (tileset_id or DEFAULT_TILESET_ID).strip()
    if not raw:
        raw = DEFAULT_TILESET_ID
    candidate = Path(raw)
    if candidate.is_absolute():
        return candidate
    if candidate.suffix.lower() != ".png":
        filename = f"{raw}.png"
    else:
        filename = raw
    root = Path(base_dir) if base_dir is not None else DEFAULT_TILESET_DIR
    return root / filename


def resolve_png_path(
    raw_path: Path | str | None,
    *,
    fallback_id: str | None = None,
    default_id: str = DEFAULT_TILESET_ID,
    map_dir: Path | str | None = None,
    base_dir: Path | str | None = None,
) -> Path:
    """Resolve um caminho PNG relativo ou absoluto usando ``pathlib.Path``."""
    text = str(raw_path).strip() if raw_path is not None else ""
    if text:
        candidate = Path(text)
        if candidate.is_absolute() or candidate.is_file():
            return candidate
        if map_dir is not None:
            local_candidate = Path(map_dir) / candidate
            if local_candidate.is_file():
                return local_candidate
        if base_dir is not None:
            base_candidate = Path(base_dir) / candidate
            if base_candidate.is_file():
                return base_candidate
        return candidate

    target_id = (
        fallback_id.strip()
        if isinstance(fallback_id, str) and fallback_id.strip()
        else default_id
    )
    resolved = resolve_tileset_path(target_id, base_dir=base_dir)
    if not resolved.is_file() and not resolved.is_absolute() and map_dir is not None:
        local_resolved = Path(map_dir) / resolved
        if local_resolved.is_file():
            return local_resolved
    return resolved


def resolve_map_tileset_path(
    map_data: Mapping[str, Any],
    *,
    map_dir: Path | str | None = None,
    base_dir: Path | str | None = None,
) -> Path:
    """Resolve o caminho PNG do tileset de um mapa (`tileset_path` ou `tileset_id`)."""
    raw_path = map_data.get("tileset_path")
    raw_id = map_data.get("tileset_id")
    return resolve_png_path(
        str(raw_path) if raw_path else None,
        fallback_id=str(raw_id) if raw_id else None,
        default_id=DEFAULT_TILESET_ID,
        map_dir=map_dir,
        base_dir=base_dir,
    )


def resolve_map_autotile_path(
    map_data: Mapping[str, Any],
    *,
    map_dir: Path | str | None = None,
    base_dir: Path | str | None = None,
) -> Path:
    """Resolve o caminho PNG do autotile de um mapa (`autotile_path` ou `autotile_id`)."""
    raw_path = map_data.get("autotile_path")
    raw_id = map_data.get("autotile_id")
    return resolve_png_path(
        str(raw_path) if raw_path else None,
        fallback_id=str(raw_id) if raw_id else None,
        default_id=DEFAULT_AUTOTILE_ID,
        map_dir=map_dir,
        base_dir=base_dir,
    )
