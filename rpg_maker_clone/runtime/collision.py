"""Verificação e resolução contínua de colisão por caixa delimitadora (AABB)."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from core.collision import (
    is_direction_blocked,
    is_directional,
    is_full_block,
    normalize_collision_code,
)
from core.map_data import DEFAULT_TILE_SIZE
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
    """Converte a matriz opcional `map_data['colisao']` em caixas AABB bloqueantes.

    Células com bloqueio total (legado ``1`` ou ``LVL_BLK``) viram AABBs sólidas.
    """
    matrix = map_data.get("colisao")
    if not isinstance(matrix, list):
        return []
    tile_size = float(map_data.get("tamanho_tile", DEFAULT_TILE_SIZE))  # type: ignore[arg-type]
    obstacles: list[AABB] = []
    for y, row in enumerate(matrix):
        if not isinstance(row, list):
            continue
        for x, cell in enumerate(row):
            code = normalize_collision_code(cell)
            if is_full_block(code):
                obstacles.append(
                    AABB(
                        x=x * tile_size,
                        y=y * tile_size,
                        width=tile_size,
                        height=tile_size,
                    )
                )
    return obstacles


def _cell_code_at(map_data: dict[str, object], col: int, row: int) -> int:
    """Retorna o código normalizado de `map_data['colisao']` na célula `(col, row)`."""
    matrix = map_data.get("colisao")
    if not isinstance(matrix, list) or not (0 <= row < len(matrix)):
        return 0
    row_data = matrix[row]
    if not isinstance(row_data, list) or not (0 <= col < len(row_data)):
        return 0
    return normalize_collision_code(row_data[col])


def is_directional_move_blocked(
    map_data: dict[str, object],
    x: float,
    y: float,
    width: float,
    height: float,
    dx: float,
    dy: float,
) -> bool:
    """Verifica se o deslocamento `(dx, dy)` é bloqueado por máscaras direcionais de `colisao`."""
    matrix = map_data.get("colisao")
    if not isinstance(matrix, list):
        return False
    tile_size = float(map_data.get("tamanho_tile", DEFAULT_TILE_SIZE))  # type: ignore[arg-type]
    if tile_size <= 0:
        return False

    new_x = x + dx
    new_y = y + dy

    start_col = int(x // tile_size)
    end_col = int((x + width - 1e-6) // tile_size)
    start_row = int(y // tile_size)
    end_row = int((y + height - 1e-6) // tile_size)

    new_start_col = int(new_x // tile_size)
    new_end_col = int((new_x + width - 1e-6) // tile_size)
    new_start_row = int(new_y // tile_size)
    new_end_row = int((new_y + height - 1e-6) // tile_size)

    # Verificar saída das células atuais e entrada nas novas células
    if dx > 0:
        if any(
            is_directional(c := _cell_code_at(map_data, end_col, r))
            and is_direction_blocked(c, "direita")
            for r in range(start_row, end_row + 1)
        ):
            return True
        if new_end_col > end_col and any(
            is_directional(c := _cell_code_at(map_data, new_end_col, r))
            and is_direction_blocked(c, "esquerda")
            for r in range(new_start_row, new_end_row + 1)
        ):
            return True
    elif dx < 0:
        if any(
            is_directional(c := _cell_code_at(map_data, start_col, r))
            and is_direction_blocked(c, "esquerda")
            for r in range(start_row, end_row + 1)
        ):
            return True
        if new_start_col < start_col and any(
            is_directional(c := _cell_code_at(map_data, new_start_col, r))
            and is_direction_blocked(c, "direita")
            for r in range(new_start_row, new_end_row + 1)
        ):
            return True

    if dy > 0:
        if any(
            is_directional(c := _cell_code_at(map_data, col, end_row))
            and is_direction_blocked(c, "baixo")
            for col in range(start_col, end_col + 1)
        ):
            return True
        if new_end_row > end_row and any(
            is_directional(c := _cell_code_at(map_data, col, new_end_row))
            and is_direction_blocked(c, "cima")
            for col in range(new_start_col, new_end_col + 1)
        ):
            return True
    elif dy < 0:
        if any(
            is_directional(c := _cell_code_at(map_data, col, start_row))
            and is_direction_blocked(c, "cima")
            for col in range(start_col, end_col + 1)
        ):
            return True
        if new_start_row < start_row and any(
            is_directional(c := _cell_code_at(map_data, col, new_start_row))
            and is_direction_blocked(c, "baixo")
            for col in range(new_start_col, new_end_col + 1)
        ):
            return True

    return False


def move_with_map_collision(
    state: MovementState,
    width: float,
    height: float,
    dir_x: float,
    dir_y: float,
    speed: float,
    dt: float,
    map_data: dict[str, object],
    extra_obstacles: Sequence[AABB] = (),
) -> tuple[float, float]:
    """Move o jogador respeitando bloqueios totais (`AABB`) e máscaras direcionais do mapa."""
    if dt <= 0.0 or speed <= 0.0:
        state.vx = 0.0
        state.vy = 0.0
        return (0.0, 0.0)

    nx, ny = normalize_vector(dir_x, dir_y)
    state.vx = nx * speed
    state.vy = ny * speed
    desired_dx = state.vx * dt
    desired_dy = state.vy * dt

    if desired_dx != 0.0 and is_directional_move_blocked(
        map_data, state.x, state.y, width, height, desired_dx, 0.0
    ):
        desired_dx = 0.0
        state.vx = 0.0
    if desired_dy != 0.0 and is_directional_move_blocked(
        map_data, state.x, state.y, width, height, 0.0, desired_dy
    ):
        desired_dy = 0.0
        state.vy = 0.0

    obstacles = combine_obstacles(
        blocking_events=extra_obstacles,
        collision_matrix_obstacles=collision_matrix_to_obstacles(map_data),
    )
    return resolve_movement(state, width, height, desired_dx, desired_dy, obstacles)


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
