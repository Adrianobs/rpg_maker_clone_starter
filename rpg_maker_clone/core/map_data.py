"""Criação, validação e persistência de mapas em UTF-8."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from core.tileset import DEFAULT_TILESET_ID

DEFAULT_SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schemas" / "map.schema.json"
DEFAULT_TILE_SIZE = 64
LAYER_COUNT = 5
DEFAULT_LAYER_SPECS: tuple[tuple[str, str], ...] = (
    ("Chão", "abaixo_jogador"),
    ("Terreno", "abaixo_jogador"),
    ("Objetos Baixos", "mesma_altura"),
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
    tamanho_tile: int = DEFAULT_TILE_SIZE,
    tileset_id: str = DEFAULT_TILESET_ID,
    tileset_path: str | None = None,
    autotile_id: str | None = None,
    autotile_path: str | None = None,
    parent_id: str | None = None,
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
        "colisao": [[0 for _ in range(largura)] for _ in range(altura)],
    }
    if tileset_path is not None:
        map_data["tileset_path"] = tileset_path
    if autotile_id is not None:
        map_data["autotile_id"] = autotile_id
    if autotile_path is not None:
        map_data["autotile_path"] = autotile_path
    if parent_id is not None:
        map_data["parent_id"] = parent_id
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


def resize_map(
    map_data: dict[str, Any],
    nova_largura: int,
    nova_altura: int,
    schema_path: Path = DEFAULT_SCHEMA_PATH,
) -> dict[str, Any]:
    """Redimensiona um mapa existente preservando os tiles existentes em todas as 5 camadas."""
    if (
        isinstance(nova_largura, bool)
        or not isinstance(nova_largura, int)
        or nova_largura < 1
    ):
        raise ValueError("nova_largura deve ser um inteiro >= 1.")
    if (
        isinstance(nova_altura, bool)
        or not isinstance(nova_altura, int)
        or nova_altura < 1
    ):
        raise ValueError("nova_altura deve ser um inteiro >= 1.")

    resized = copy.deepcopy(map_data)
    altura_antiga = len(resized["camadas"][0]["dados"]) if resized.get("camadas") else 0
    largura_antiga = (
        len(resized["camadas"][0]["dados"][0])
        if altura_antiga > 0
        else 0
    )

    limite_y = min(altura_antiga, nova_altura)
    limite_x = min(largura_antiga, nova_largura)

    for camada in resized["camadas"]:
        dados_antigos = camada["dados"]
        novos_dados = [[-1 for _ in range(nova_largura)] for _ in range(nova_altura)]
        for y in range(min(len(dados_antigos), limite_y)):
            linha_antiga = dados_antigos[y]
            for x in range(min(len(linha_antiga), limite_x)):
                novos_dados[y][x] = linha_antiga[x]
        camada["dados"] = novos_dados

    if "colisao" in resized and isinstance(resized["colisao"], list):
        colisao_antiga = resized["colisao"]
        nova_colisao = [[0 for _ in range(nova_largura)] for _ in range(nova_altura)]
        for y in range(min(len(colisao_antiga), nova_altura)):
            linha_antiga = colisao_antiga[y]
            if not isinstance(linha_antiga, list):
                continue
            for x in range(min(len(linha_antiga), nova_largura)):
                val = linha_antiga[x]
                if isinstance(val, bool):
                    nova_colisao[y][x] = 1 if val else 0
                elif isinstance(val, int) and 0 <= val <= 127:
                    nova_colisao[y][x] = val
                else:
                    nova_colisao[y][x] = 0
        resized["colisao"] = nova_colisao

    if "eventos" in resized and isinstance(resized["eventos"], list):
        eventos_filtrados: list[Any] = []
        for ev in resized["eventos"]:
            if not isinstance(ev, dict):
                continue
            pos = ev.get("position")
            if isinstance(pos, (list, tuple)) and len(pos) >= 2:
                ex, ey = int(pos[0]), int(pos[1])
                if not (0 <= ex < nova_largura and 0 <= ey < nova_altura):
                    continue
            eventos_filtrados.append(ev)
        resized["eventos"] = eventos_filtrados

    resized["largura"] = nova_largura
    resized["altura"] = nova_altura
    validate_map_data(resized, schema_path=schema_path)
    return resized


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
