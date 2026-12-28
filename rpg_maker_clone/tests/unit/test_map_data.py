"""Testes unitários para criação, gravação, leitura e validação de mapas."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from jsonschema import ValidationError

from core.map_data import create_map, load_map, save_map
from core.tileset import DEFAULT_TILESET_ID, resolve_tileset_path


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


def test_create_map_initializes_collision_matrix_and_default_depths() -> None:
    mapa = create_map(
        map_id="mapa_profundidade",
        nome="Mapa Profundidade",
        largura=6,
        altura=4,
    )

    assert "colisao" in mapa
    assert len(mapa["colisao"]) == 4
    assert all(len(linha) == 6 for linha in mapa["colisao"])
    assert all(valor == 0 for linha in mapa["colisao"] for valor in linha)

    profundidades = [camada["posicao_vertical"] for camada in mapa["camadas"]]
    assert profundidades == [
        "abaixo_jogador",
        "abaixo_jogador",
        "mesma_altura",
        "acima_jogador",
        "acima_jogador",
    ]


def test_load_legacy_map_without_collision_and_without_mesma_altura(tmp_path: Path) -> None:
    mapa_legado = create_map(
        map_id="legado_001",
        nome="Mapa Legado",
        largura=4,
        altura=3,
    )
    mapa_legado.pop("colisao")
    mapa_legado["camadas"][2]["posicao_vertical"] = "abaixo_jogador"

    arquivo = tmp_path / "legado.json"
    arquivo.write_text(json.dumps(mapa_legado, ensure_ascii=False), encoding="utf-8")

    recarregado = load_map(arquivo)
    assert "colisao" not in recarregado
    assert recarregado["camadas"][2]["posicao_vertical"] == "abaixo_jogador"


def test_create_map_default_tileset_resolves_to_existing_png() -> None:
    mapa = create_map("padrao_ts", "Mapa Tileset Padrão", largura=8, altura=6)
    assert mapa["tileset_id"] == DEFAULT_TILESET_ID
    assert resolve_tileset_path(mapa["tileset_id"]).is_file()
