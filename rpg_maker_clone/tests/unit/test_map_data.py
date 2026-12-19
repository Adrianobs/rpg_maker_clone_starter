"""Testes unitários para criação, gravação, leitura e validação de mapas."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from jsonschema import ValidationError

from core.map_data import create_map, load_map, save_map


def test_create_map_has_five_layers_and_dimensions() -> None:
    mapa = create_map(
        map_id="mapa_001",
        nome="Floresta Sombria",
        largura=20,
        altura=15,
        tamanho_tile=32,
        tileset_id="floresta",
    )

    assert mapa["id"] == "mapa_001"
    assert mapa["nome"] == "Floresta Sombria"
    assert mapa["largura"] == 20
    assert mapa["altura"] == 15
    assert mapa["tamanho_tile"] == 32
    assert mapa["tileset_id"] == "floresta"
    assert len(mapa["camadas"]) == 5
    assert mapa["eventos"] == []
    for indice, camada in enumerate(mapa["camadas"]):
        assert camada["indice"] == indice
        assert len(camada["dados"]) == 15
        assert all(len(linha) == 20 for linha in camada["dados"])


def test_save_and_load_map_utf8_preserves_layers(tmp_path: Path) -> None:
    mapa = create_map(
        map_id="vila_acao",
        nome="Vila do Dragão — Estação",
        largura=20,
        altura=15,
        tamanho_tile=32,
        tileset_id="vila",
    )
    mapa["camadas"][0]["dados"][0][0] = 3
    mapa["camadas"][4]["dados"][14][19] = 7

    destino = tmp_path / "mapas" / "vila.json"
    saved_path = save_map(mapa, destino)

    assert saved_path == destino
    assert "Vila do Dragão — Estação" in destino.read_text(encoding="utf-8")

    recarregado = load_map(destino)
    assert recarregado == mapa
    assert recarregado["camadas"][0]["dados"][0][0] == 3
    assert recarregado["camadas"][4]["dados"][14][19] == 7


def test_load_map_with_missing_layers_raises_validation_error(tmp_path: Path) -> None:
    mapa_invalido = create_map(
        map_id="invalido",
        nome="Mapa Incompleto",
        largura=10,
        altura=10,
    )
    mapa_invalido["camadas"] = mapa_invalido["camadas"][:3]

    arquivo = tmp_path / "incompleto.json"
    arquivo.write_text(json.dumps(mapa_invalido, ensure_ascii=False), encoding="utf-8")

    with pytest.raises(ValidationError):
        load_map(arquivo)
