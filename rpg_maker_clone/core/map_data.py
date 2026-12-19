"""Criação, validação e persistência de mapas em UTF-8."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

DEFAULT_SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schemas" / "map.schema.json"
LAYER_COUNT = 5
DEFAULT_LAYER_SPECS: tuple[tuple[str, str], ...] = (
    ("Chão", "abaixo_jogador"),
    ("Terreno", "abaixo_jogador"),
    ("Objetos Baixos", "abaixo_jogador"),
    ("Objetos Altos", "acima_jogador"),
    ("Telhados e Copa", "acima_jogador"),
)


def load_map_schema(schema_path: Path = DEFAULT_SCHEMA_PATH) -> dict[str, Any]:
    """Carrega o JSON Schema de mapas em UTF-8."""
    with Path(schema_path).open("r", encoding="utf-8") as file:
        return json.load(file)


def validate_map_data(
    map_data: dict[str, Any],
    schema_path: Path = DEFAULT_SCHEMA_PATH,
) -> None:
    """Valida um dicionário de mapa contra `schemas/map.schema.json`."""
    schema = load_map_schema(schema_path)
    validator = Draft202012Validator(schema)
    validator.validate(map_data)


def create_map(
    map_id: str,
    nome: str,
    largura: int,
    altura: int,
    tamanho_tile: int = 32,
    tileset_id: str = "default",
) -> dict[str, Any]:
    """Cria um mapa válido com exatamente 5 camadas preenchidas com -1."""
    camadas = [
        {
            "indice": indice,
            "nome": layer_name,
            "posicao_vertical": vertical_pos,
            "visivel": True,
            "opacidade": 1.0,
            "travada": False,
            "dados": [[-1 for _ in range(largura)] for _ in range(altura)],
        }
        for indice, (layer_name, vertical_pos) in enumerate(DEFAULT_LAYER_SPECS)
    ]
    map_data: dict[str, Any] = {
        "id": map_id,
        "nome": nome,
        "largura": largura,
        "altura": altura,
        "tamanho_tile": tamanho_tile,
        "tileset_id": tileset_id,
        "camadas": camadas,
        "eventos": [],
    }
    validate_map_data(map_data)
    return map_data


def save_map(
    map_data: dict[str, Any],
    file_path: Path | str,
    schema_path: Path = DEFAULT_SCHEMA_PATH,
) -> Path:
    """Valida e salva um mapa em JSON UTF-8."""
    validate_map_data(map_data, schema_path=schema_path)
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        json.dump(map_data, file, ensure_ascii=False, indent=2)
    return path


def load_map(
    file_path: Path | str,
    schema_path: Path = DEFAULT_SCHEMA_PATH,
) -> dict[str, Any]:
    """Carrega e valida um mapa JSON em UTF-8."""
    path = Path(file_path)
    with path.open("r", encoding="utf-8") as file:
        map_data = json.load(file)
    validate_map_data(map_data, schema_path=schema_path)
    return map_data
