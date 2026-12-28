"""Testes unitários para schemas de mapa/projeto, hierarquia de mapas e metadados de tileset."""

from __future__ import annotations

from pathlib import Path

import pytest

from core.map_data import create_map, resize_map, validate_map_data
from core.project_data import (
    add_map_node,
    create_project,
    load_project,
    remove_map_node,
    save_project,
    update_map_node,
    validate_project_data,
)


def test_legacy_map_without_optional_fields_is_valid() -> None:
    mapa = create_map("mapa_legado", "Mapa Legado", 10, 8)
    for field in ("tileset_path", "autotile_id", "autotile_path", "parent_id"):
        assert field not in mapa
    validate_map_data(mapa)


def test_resize_map_preserves_tileset_and_autotile_metadata() -> None:
    mapa = create_map(
        "mapa_floresta",
        "Floresta",
        10,
        8,
        tileset_path="assets/tilesets/floresta.png",
        autotile_id="agua_01",
        autotile_path="assets/tilesets/agua_autotile.png",
        parent_id="mundo",
    )
    resized = resize_map(mapa, 16, 12)
    assert resized["largura"] == 16
    assert resized["altura"] == 12
    assert resized["tileset_path"] == "assets/tilesets/floresta.png"
    assert resized["autotile_id"] == "agua_01"
    assert resized["autotile_path"] == "assets/tilesets/agua_autotile.png"
    assert resized["parent_id"] == "mundo"
    validate_map_data(resized)


def test_add_root_and_submap_persist_in_utf8(tmp_path: Path) -> None:
    project = create_project(nome="Meu RPG", mapa_inicial="mapa_raiz", mapas=[])
    project = add_map_node(project, "mapa_raiz", "Continente Central", parent_id=None)
    project = add_map_node(project, "vila_01", "Vila da Árvore", parent_id="mapa_raiz")
    validate_project_data(project)

    project_file = tmp_path / "project.json"
    save_project(project, project_file)
    reloaded = load_project(project_file)

    assert len(reloaded["mapas"]) == 2
    assert reloaded["mapas"][0]["parent_id"] is None
    assert reloaded["mapas"][1]["parent_id"] == "mapa_raiz"
    assert reloaded["mapas"][1]["nome"] == "Vila da Árvore"


def test_update_map_node_and_remove_only_map_guard() -> None:
    project = create_project(
        nome="RPG",
        mapa_inicial="m1",
        mapas=[{"id": "m1", "nome": "Inicial", "parent_id": None, "arquivo": "maps/m1.json"}],
    )
    updated = update_map_node(project, "m1", nome="Castelo")
    assert updated["mapas"][0]["nome"] == "Castelo"

    with pytest.raises(ValueError):
        remove_map_node(updated, "m1")

    with_child = add_map_node(updated, "m2", "Masmorra", parent_id="m1")
    with pytest.raises(ValueError):
        remove_map_node(with_child, "m1")

    with_sibling = add_map_node(with_child, "m3", "Floresta", parent_id=None)
    after_remove = remove_map_node(with_sibling, "m1")
    assert [m["id"] for m in after_remove["mapas"]] == ["m3"]
    assert after_remove["mapa_inicial"] == "m3"
