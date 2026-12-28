"""Constantes e funções puras para codificação e decodificação de colisão direcional."""

from __future__ import annotations

# Códigos legados / básicos
COLLISION_FREE: int = 0
COLLISION_BLOCK_ALL: int = 1

# Bitmask direcional (16..31)
FLAG_DIRECTIONAL: int = 0x10  # 16
BLOCK_UP: int = 0x01          # 1 (bit 0)
BLOCK_DOWN: int = 0x02        # 2 (bit 1)
BLOCK_LEFT: int = 0x04        # 4 (bit 2)
BLOCK_RIGHT: int = 0x08       # 8 (bit 3)

DIRECTIONAL_MASK: int = BLOCK_UP | BLOCK_DOWN | BLOCK_LEFT | BLOCK_RIGHT  # 15

# Níveis de colisão / camada (32, 64, 96)
LVL_0: int = 0x20    # 32 - livre / nível 0
LVL_1: int = 0x40    # 64 - nível 1
LVL_BLK: int = 0x60  # 96 - bloqueio total (nível BLK)

LEVEL_MASK: int = 0x60  # bits 5 e 6

_DIRECTION_TO_BIT: dict[str, int] = {
    "cima": BLOCK_UP,
    "up": BLOCK_UP,
    "norte": BLOCK_UP,
    "baixo": BLOCK_DOWN,
    "down": BLOCK_DOWN,
    "sul": BLOCK_DOWN,
    "esquerda": BLOCK_LEFT,
    "left": BLOCK_LEFT,
    "oeste": BLOCK_LEFT,
    "direita": BLOCK_RIGHT,
    "right": BLOCK_RIGHT,
    "leste": BLOCK_RIGHT,
}


def encode_directional(
    *,
    up: bool = False,
    down: bool = False,
    left: bool = False,
    right: bool = False,
) -> int:
    """Codifica uma máscara de bloqueio direcional com ``FLAG_DIRECTIONAL``."""
    mask = 0
    if up:
        mask |= BLOCK_UP
    if down:
        mask |= BLOCK_DOWN
    if left:
        mask |= BLOCK_LEFT
    if right:
        mask |= BLOCK_RIGHT
    if mask == 0:
        return COLLISION_FREE
    return FLAG_DIRECTIONAL | mask


def is_full_block(code: int) -> bool:
    """Retorna ``True`` se o código representar bloqueio total (legado ``1`` ou ``LVL_BLK``)."""
    return code == COLLISION_BLOCK_ALL or code == LVL_BLK


def is_free(code: int) -> bool:
    """Retorna ``True`` se o código representar célula totalmente livre."""
    return code == COLLISION_FREE or code == LVL_0


def is_directional(code: int) -> bool:
    """Retorna ``True`` se o código possuir a flag de colisão direcional."""
    return bool(code & FLAG_DIRECTIONAL)


def get_level(code: int) -> int | None:
    """Retorna a constante de nível (``LVL_0``, ``LVL_1``, ``LVL_BLK``) ou ``None``."""
    level = code & LEVEL_MASK
    if level in (LVL_0, LVL_1, LVL_BLK):
        return level
    return None


def decode_collision(code: int) -> dict[str, bool]:
    """Decodifica um código de colisão em bloqueios para as 4 direções."""
    if is_full_block(code):
        return {"cima": True, "baixo": True, "esquerda": True, "direita": True}
    if is_directional(code):
        return {
            "cima": bool(code & BLOCK_UP),
            "baixo": bool(code & BLOCK_DOWN),
            "esquerda": bool(code & BLOCK_LEFT),
            "direita": bool(code & BLOCK_RIGHT),
        }
    return {"cima": False, "baixo": False, "esquerda": False, "direita": False}


def is_direction_blocked(code: int, direction: str) -> bool:
    """Consulta se a direção especificada está bloqueada para o código informado.

    Aceita ``"cima"``, ``"baixo"``, ``"esquerda"``, ``"direita"`` (e equivalentes em inglês).
    """
    if is_full_block(code):
        return True
    if not is_directional(code):
        return False
    key = direction.strip().lower()
    bit = _DIRECTION_TO_BIT.get(key)
    if bit is None:
        raise ValueError(f"Direção inválida: {direction!r}")
    return bool(code & bit)


def normalize_collision_code(value: object) -> int:
    """Converte um valor bruto de célula de colisão para inteiro válido em ``0..127``."""
    if isinstance(value, bool):
        return COLLISION_BLOCK_ALL if value else COLLISION_FREE
    if isinstance(value, int) and 0 <= value <= 127:
        return value
    return COLLISION_FREE


def is_passable_for_spawn(value: object) -> bool:
    """Retorna ``True`` se a célula puder receber o spawn do jogador.

    Aceita ``0``, ``LVL_0``, ``LVL_1`` e células direcionais não totalmente bloqueadas;
    rejeita bloqueio total legado (``1``), ``LVL_BLK`` e máscaras com as 4 direções bloqueadas.
    """
    code = normalize_collision_code(value)
    if is_full_block(code) or get_level(code) == LVL_BLK:
        return False
    return not (is_directional(code) and (code & DIRECTIONAL_MASK) == DIRECTIONAL_MASK)
