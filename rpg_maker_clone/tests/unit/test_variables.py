"""Testes unitários para o repositório de variáveis tipadas."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from jsonschema import ValidationError

from core.variables import VariableStore


def test_crud_all_five_types() -> None:
    store = VariableStore()
    store.create("nivel", "int", 10)
    store.create("velocidade", "float", 2.5)
    store.create("nome_heroi", "str", "Aventureiro Ágil")
    store.create("porta_aberta", "bool", True)
    store.create("inventario", "list", ["espada", "poção", 3])

    assert store.get("nivel") == 10
    assert store.get_type("nivel") == "int"
    assert store.get("velocidade") == 2.5
    assert store.get("nome_heroi") == "Aventureiro Ágil"
    assert store.get("porta_aberta") is True
    assert store.get("inventario") == ["espada", "poção", 3]

    store.set("nivel", 11)
    assert store.get("nivel") == 11

    store.delete("porta_aberta")
    with pytest.raises(KeyError):
        store.get("porta_aberta")


def test_incompatible_type_raises_error() -> None:
    store = VariableStore()
    store.create("ouro", "int", 100)

    with pytest.raises(TypeError):
        store.set("ouro", "cem")

    with pytest.raises(TypeError):
        store.set("ouro", True)

    with pytest.raises(TypeError):
        store.create("ativo", "bool", 1)

    with pytest.raises(ValueError):
        store.create("invalida", "dict", {})


def test_save_and_load_mixed_types_utf8(tmp_path: Path) -> None:
    store = VariableStore()
    store.create("vida", "int", 100)
    store.create("multiplicador", "float", 1.75)
    store.create("mensagem", "str", "Missão concluída: Coração do Dragão!")
    store.create("chefe_derrotado", "bool", False)
    store.create("chaves", "list", ["chave_bronze", "chave_ouro"])

    destino = tmp_path / "dados" / "variaveis.json"
    saved_path = store.save(destino)

    assert saved_path == destino
    assert "Missão concluída: Coração do Dragão!" in destino.read_text(encoding="utf-8")

    recarregado = VariableStore.load(destino)
    assert recarregado.to_dict() == store.to_dict()
    assert type(recarregado.get("vida")) is int
    assert type(recarregado.get("multiplicador")) is float
    assert type(recarregado.get("mensagem")) is str
    assert type(recarregado.get("chefe_derrotado")) is bool
    assert type(recarregado.get("chaves")) is list


def test_load_invalid_schema_raises_validation_error(tmp_path: Path) -> None:
    arquivo = tmp_path / "invalido.json"
    payload = {"quebrada": {"tipo": "complex", "valor": 123}}
    arquivo.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    with pytest.raises(ValidationError):
        VariableStore.load(arquivo)
