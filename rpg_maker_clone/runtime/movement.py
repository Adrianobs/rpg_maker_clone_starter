"""Movimento em 8 direções com coordenadas em ponto flutuante e normalização diagonal."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass


@dataclass
class MovementState:
    """Estado espacial do jogador em coordenadas de ponto flutuante."""

    x: float = 0.0
    y: float = 0.0
    vx: float = 0.0
    vy: float = 0.0

    @property
    def position(self) -> tuple[float, float]:
        """Retorna a posição atual ``(x, y)``."""
        return (self.x, self.y)


def normalize_vector(dx: float, dy: float) -> tuple[float, float]:
    """Normaliza o vetor ``(dx, dy)`` para comprimento unitário quando não nulo."""
    length = math.hypot(dx, dy)
    if length == 0.0:
        return (0.0, 0.0)
    return (dx / length, dy / length)


def read_direction_vector(
    *,
    left: bool = False,
    right: bool = False,
    up: bool = False,
    down: bool = False,
) -> tuple[float, float]:
    """Calcula o vetor de direção normalizado em 8 direções a partir de entradas booleanas."""
    dx = float(right) - float(left)
    dy = float(down) - float(up)
    return normalize_vector(dx, dy)


def direction_from_keys(
    keys: Mapping[int, bool],
    *,
    left_key: int,
    right_key: int,
    up_key: int,
    down_key: int,
) -> tuple[float, float]:
    """Lê um mapeamento de teclas e retorna o vetor de direção normalizado em 8 direções."""
    return read_direction_vector(
        left=bool(keys.get(left_key, False)),
        right=bool(keys.get(right_key, False)),
        up=bool(keys.get(up_key, False)),
        down=bool(keys.get(down_key, False)),
    )


def apply_movement(
    state: MovementState,
    dx: float,
    dy: float,
    speed: float,
    dt: float,
) -> tuple[float, float]:
    """Atualiza ``state`` aplicando o vetor normalizado, velocidade e ``dt``.

    Retorna o deslocamento aplicado ``(delta_x, delta_y)``.
    """
    if dt <= 0.0 or speed <= 0.0:
        state.vx = 0.0
        state.vy = 0.0
        return (0.0, 0.0)

    nx, ny = normalize_vector(dx, dy)
    state.vx = nx * speed
    state.vy = ny * speed

    delta_x = state.vx * dt
    delta_y = state.vy * dt
    state.x += delta_x
    state.y += delta_y
    return (delta_x, delta_y)
