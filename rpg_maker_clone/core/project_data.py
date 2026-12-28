"""Operações puras de hierarquia de mapas no projeto (sem dependências de UI)."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

DEFAULT_PROJECT_SCHEMA_PATH = (
    Path(__file__).resolve().parent.parent / "schemas" / "project.schema.json"
)
DEFAULT_TILE_SIZE = 32


def load_project_schema(schema_path: Path = DEFAULT_PROJECT_SCHEMA_PATH) -> dict[str, Any]:
    """Carrega o JSON Schema de projeto em UTF-8."""
    with Path(schema_path).open("r", encoding="utf-8") as file:
        return json.load(file)


def validate_project_data(
    project_data: dict[str, Any],
    schema_path: Path = DEFAULT_PROJECT_SCHEMA_PATH,
) -> None:
    """Valida um dicionário de projeto contra `schemas/project.schema.json`."""
    schema = load_project_schema(schema_path)
    validator = Draft202012Validator(schema)
    validator.validate(project_data)


def create_project(
    nome: str,
    mapa_inicial: str,
    versao: str = "1.0.0",
    tamanho_tile_padrao: int = DEFAULT_TILE_SIZE,
    mapas: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Cria um dicionário de projeto válido."""
    project_data: dict[str, Any] = {
        "nome": nome,
        "versao": versao,
        "mapa_inicial": mapa_inicial,
        "tamanho_tile_padrao": tamanho_tile_padrao,
    }
    if mapas is not None:
        project_data["mapas"] = copy.deepcopy(mapas)
    validate_project_data(project_data)
    return project_data


def save_project(
    project_data: dict[str, Any],
    file_path: Path | str,
    schema_path: Path = DEFAULT_PROJECT_SCHEMA_PATH,
) -> Path:
    """Valida e salva um projeto em JSON UTF-8."""
    validate_project_data(project_data, schema_path=schema_path)
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        json.dump(project_data, file, ensure_ascii=False, indent=2)
    return path


def load_project(
    file_path: Path | str,
    schema_path: Path = DEFAULT_PROJECT_SCHEMA_PATH,
) -> dict[str, Any]:
    """Carrega e valida um projeto JSON em UTF-8."""
    path = Path(file_path)
    with path.open("r", encoding="utf-8") as file:
        project_data = json.load(file)
    validate_project_data(project_data, schema_path=schema_path)
    return project_data


def add_map_node(
    project_data: dict[str, Any],
    map_id: str,
    nome: str,
    parent_id: str | None = None,
    arquivo: str | None = None,
) -> dict[str, Any]:
    """Adiciona um nó de mapa (raiz ou submapa) ao projeto com validação."""
    updated = copy.deepcopy(project_data)
    mapas = list(updated.get("mapas", []))
    if any(m["id"] == map_id for m in mapas):
        raise ValueError(f"Já existe um mapa com id '{map_id}'.")
    if parent_id is not None and not any(m["id"] == parent_id for m in mapas):
        raise ValueError(f"Mapa pai '{parent_id}' não encontrado.")
    node: dict[str, Any] = {
        "id": map_id,
        "nome": nome,
        "parent_id": parent_id,
        "arquivo": arquivo or f"maps/{map_id}.json",
    }
    mapas.append(node)
    updated["mapas"] = mapas
    validate_project_data(updated)
    return updated


def update_map_node(
    project_data: dict[str, Any],
    map_id: str,
    nome: str | None = None,
    parent_id: str | None = ...,  # type: ignore[assignment]
    arquivo: str | None = None,
) -> dict[str, Any]:
    """Atualiza metadados de um nó de mapa existente."""
    updated = copy.deepcopy(project_data)
    mapas = list(updated.get("mapas", []))
    target = next((m for m in mapas if m["id"] == map_id), None)
    if target is None:
        raise ValueError(f"Mapa '{map_id}' não encontrado.")
    if nome is not None:
        target["nome"] = nome
    if parent_id is not ...:
        if parent_id == map_id:
            raise ValueError("Um mapa não pode ser pai de si mesmo.")
        if parent_id is not None and not any(m["id"] == parent_id for m in mapas):
            raise ValueError(f"Mapa pai '{parent_id}' não encontrado.")
        target["parent_id"] = parent_id
    if arquivo is not None:
        target["arquivo"] = arquivo
    updated["mapas"] = mapas
    validate_project_data(updated)
    return updated


def remove_map_node(
    project_data: dict[str, Any],
    map_id: str,
) -> dict[str, Any]:
    """Remove um nó de mapa (e seus descendentes), impedindo remover o único mapa."""
    updated = copy.deepcopy(project_data)
    mapas = list(updated.get("mapas", []))
    if not any(m["id"] == map_id for m in mapas):
        raise ValueError(f"Mapa '{map_id}' não encontrado.")

    to_remove: set[str] = {map_id}
    changed = True
    while changed:
        changed = False
        for m in mapas:
            if m["id"] not in to_remove and m.get("parent_id") in to_remove:
                to_remove.add(m["id"])
                changed = True

    remaining = [m for m in mapas if m["id"] not in to_remove]
    if not remaining:
        raise ValueError("Não é possível remover o único mapa do projeto.")

    updated["mapas"] = remaining
    if updated.get("mapa_inicial") in to_remove:
        updated["mapa_inicial"] = remaining[0]["id"]
    validate_project_data(updated)
    return updated
