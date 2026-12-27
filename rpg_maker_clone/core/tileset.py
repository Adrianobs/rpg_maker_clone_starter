"""Lógica pura de validação, fatiamento e resolução de tilesets PNG."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

DEFAULT_TILESET_DIR = Path("assets") / "tilesets"
DEFAULT_TILESET_ID = "tileset_padrao"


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
