"""Motor de execução em pygame-ce."""

from runtime.collision import (
    AABB,
    combine_obstacles,
    move_with_collision,
    resolve_movement,
)
from runtime.loop import FixedTimestepLoop
from runtime.movement import (
    MovementState,
    apply_movement,
    direction_from_keys,
    normalize_vector,
    read_direction_vector,
)
from runtime.renderer import (
    LayeredRenderer,
    RenderLayer,
    partition_layers,
)

__all__ = [
    "AABB",
    "FixedTimestepLoop",
    "LayeredRenderer",
    "MovementState",
    "RenderLayer",
    "apply_movement",
    "combine_obstacles",
    "direction_from_keys",
    "move_with_collision",
    "normalize_vector",
    "partition_layers",
    "read_direction_vector",
    "resolve_movement",
]
