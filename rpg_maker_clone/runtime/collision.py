"""Verificação e resolução contínua de colisão por caixa delimitadora (AABB)."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from runtime.movement import MovementState, normalize_vector


@dataclass(frozen=True)
class AABB:
    """Caixa delimitadora alinhada aos eixos (Axis-Aligned Bounding Box)."""

    x: float
    y: float
    width: float
    height: float

    @property
    def left(self) -> float:
        """Limite esquerdo da caixa."""
        return self.x

    @property
    def right(self) -> float:
        """Limite direito da caixa."""
        return self.x + self.width

    @property
    def top(self) -> float:
        """Limite superior da caixa."""
        return self.y

    @property
    def bottom(self) -> float:
        """Limite inferior da caixa."""
        return self.y + self.height

    def intersects(self, other: AABB) -> bool:
        """Retorna ``True`` se houver sobreposição com ``other``."""
        return (
            self.left < other.right
            and self.right > other.left
            and self.top < other.bottom
            and self.bottom > other.top
        )


def combine_obstacles(
    solid_tiles: Iterable[AABB] = (),
    blocking_events: Iterable[AABB] = (),
    collision_matrix_obstacles: Iterable[AABB] = (),
) -> list[AABB]:
    """Combina tiles sólidos, eventos bloqueantes e células de `colisao`."""
    return [*solid_tiles, *blocking_events, *collision_matrix_obstacles]


def collision_matrix_to_obstacles(map_data: dict[str, object]) -> list[AABB]:
    """Converte a matriz opcional `map_data['colisao']` em caixas AABB bloqueantes."""
    matrix = map_data.get("colisao")
    if not isinstance(matrix, list):
        return []
    tile_size = float(map_data.get("tamanho_tile", 32))  # type: ignore[arg-type]
    obstacles: list[AABB] = []
    for y, row in enumerate(matrix):
        if not isinstance(row, list):
            continue
        for x, cell in enumerate(row):
            if cell == 1:
                obstacles.append(
                    AABB(
                        x=x * tile_size,
                        y=y * tile_size,
                        width=tile_size,
                        height=tile_size,
                    )
                )
    return obstacles


def _resolve_axis_x(
    x: float,
    y: float,
    width: float,
    height: float,
    dx: float,
    obstacles: Sequence[AABB],
) -> tuple[float, bool]:
    """Resolve o deslocamento contínuo no eixo X contra os obstáculos."""
    if dx == 0.0:
        return (x, False)

    target_x = x + dx
    collided = False

    if dx > 0.0:
        swept_left = x
        swept_right = target_x + width
        for obs in obstacles:
            if y >= obs.bottom or y + height <= obs.top:
                continue
            if obs.left >= x + width and obs.left < swept_right and swept_left < obs.right:
                target_x = min(target_x, obs.left - width)
                collided = True
    else:
        swept_left = target_x
        swept_right = x + width
        for obs in obstacles:
            if y >= obs.bottom or y + height <= obs.top:
                continue
            if obs.right <= x and obs.right > swept_left and swept_right > obs.left:
                target_x = max(target_x, obs.right)
                collided = True

    return (target_x, collided)


def _resolve_axis_y(
    x: float,
    y: float,
    width: float,
    height: float,
    dy: float,
    obstacles: Sequence[AABB],
) -> tuple[float, bool]:
    """Resolve o deslocamento contínuo no eixo Y contra os obstáculos."""
    if dy == 0.0:
        return (y, False)

    target_y = y + dy
    collided = False

    if dy > 0.0:
        swept_top = y
        swept_bottom = target_y + height
        for obs in obstacles:
            if x >= obs.right or x + width <= obs.left:
                continue
            if obs.top >= y + height and obs.top < swept_bottom and swept_top < obs.bottom:
                target_y = min(target_y, obs.top - height)
                collided = True
    else:
        swept_top = target_y
        swept_bottom = y + height
        for obs in obstacles:
            if x >= obs.right or x + width <= obs.left:
                continue
            if obs.bottom <= y and obs.bottom > swept_top and swept_bottom > obs.top:
                target_y = max(target_y, obs.bottom)
                collided = True

    return (target_y, collided)


def resolve_movement(
    state: MovementState,
    width: float,
    height: float,
    dx: float,
    dy: float,
    obstacles: Sequence[AABB],
) -> tuple[float, float]:
    """Aplica ``(dx, dy)`` com resolução contínua em eixos separados.

    Impede tunelamento em alta velocidade e permite deslizamento ao longo das
    superfícies dos obstáculos. Retorna o deslocamento efetivamente aplicado.
    """
    start_x = state.x
    start_y = state.y

    new_x, hit_x = _resolve_axis_x(start_x, start_y, width, height, dx, obstacles)
    new_y, hit_y = _resolve_axis_y(new_x, start_y, width, height, dy, obstacles)

    state.x = new_x
    state.y = new_y
    if hit_x:
        state.vx = 0.0
    if hit_y:
        state.vy = 0.0

    return (new_x - start_x, new_y - start_y)


def move_with_collision(
    state: MovementState,
    width: float,
    height: float,
    dir_x: float,
    dir_y: float,
    speed: float,
    dt: float,
    obstacles: Sequence[AABB],
) -> tuple[float, float]:
    """Normaliza a direção, aplica velocidade e ``dt``, e resolve colisão contínua."""
    if dt <= 0.0 or speed <= 0.0:
        state.vx = 0.0
        state.vy = 0.0
        return (0.0, 0.0)

    nx, ny = normalize_vector(dir_x, dir_y)
    state.vx = nx * speed
    state.vy = ny * speed

    desired_dx = state.vx * dt
    desired_dy = state.vy * dt
    return resolve_movement(state, width, height, desired_dx, desired_dy, obstacles)
