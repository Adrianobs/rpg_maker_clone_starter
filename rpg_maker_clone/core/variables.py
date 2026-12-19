"""Repositório de variáveis tipadas com validação JSON Schema e persistência UTF-8."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

DEFAULT_SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schemas" / "variables.schema.json"
SUPPORTED_TYPES: tuple[str, ...] = ("int", "float", "str", "bool", "list")


def load_variables_schema(schema_path: Path = DEFAULT_SCHEMA_PATH) -> dict[str, Any]:
    """Carrega o JSON Schema de variáveis em UTF-8."""
    with Path(schema_path).open("r", encoding="utf-8") as file:
        return json.load(file)


def validate_value_type(tipo: str, valor: Any) -> None:
    """Valida se `valor` corresponde exatamente ao `tipo` declarado."""
    if tipo not in SUPPORTED_TYPES:
        raise ValueError(f"Tipo de variável não suportado: {tipo!r}. Use um de {SUPPORTED_TYPES}.")

    if tipo == "int":
        valid = isinstance(valor, int) and not isinstance(valor, bool)
    elif tipo == "float":
        valid = isinstance(valor, float)
    elif tipo == "str":
        valid = isinstance(valor, str)
    elif tipo == "bool":
        valid = isinstance(valor, bool)
    else:
        valid = isinstance(valor, list)

    if not valid:
        raise TypeError(
            f"Valor incompatível para o tipo {tipo!r}: recebido {type(valor).__name__} ({valor!r})."
        )


def validate_variables_data(
    variables_data: dict[str, Any],
    schema_path: Path = DEFAULT_SCHEMA_PATH,
) -> None:
    """Valida o dicionário contra `schemas/variables.schema.json` e checa tipos declarados."""
    schema = load_variables_schema(schema_path)
    validator = Draft202012Validator(schema)
    validator.validate(variables_data)

    for nome, entry in variables_data.items():
        tipo = entry["tipo"]
        valor = entry["valor"]
        try:
            validate_value_type(tipo, valor)
        except (ValueError, TypeError) as exc:
            raise TypeError(f"Variável {nome!r} inválida: {exc}") from exc


class VariableStore:
    """Repositório em memória de variáveis tipadas com persistência UTF-8."""

    def __init__(self, initial: dict[str, dict[str, Any]] | None = None) -> None:
        self._data: dict[str, dict[str, Any]] = {}
        if initial is not None:
            validate_variables_data(initial)
            self._data = deepcopy(initial)

    def create(self, nome: str, tipo: str, valor: Any) -> None:
        """Cria uma nova variável validando seu tipo."""
        if nome in self._data:
            raise ValueError(f"Variável {nome!r} já existe.")
        validate_value_type(tipo, valor)
        self._data[nome] = {"tipo": tipo, "valor": deepcopy(valor)}

    def get(self, nome: str) -> Any:
        """Retorna o valor da variável informada."""
        if nome not in self._data:
            raise KeyError(f"Variável {nome!r} não encontrada.")
        return deepcopy(self._data[nome]["valor"])

    def get_type(self, nome: str) -> str:
        """Retorna o tipo declarado da variável informada."""
        if nome not in self._data:
            raise KeyError(f"Variável {nome!r} não encontrada.")
        return self._data[nome]["tipo"]

    def set(self, nome: str, valor: Any) -> None:
        """Atualiza o valor de uma variável existente respeitando o tipo declarado."""
        if nome not in self._data:
            raise KeyError(f"Variável {nome!r} não encontrada.")
        tipo = self._data[nome]["tipo"]
        validate_value_type(tipo, valor)
        self._data[nome]["valor"] = deepcopy(valor)

    def delete(self, nome: str) -> None:
        """Remove uma variável do repositório."""
        if nome not in self._data:
            raise KeyError(f"Variável {nome!r} não encontrada.")
        del self._data[nome]

    def to_dict(self) -> dict[str, dict[str, Any]]:
        """Retorna uma cópia serializável do dicionário de variáveis."""
        return deepcopy(self._data)

    def save(
        self,
        file_path: Path | str,
        schema_path: Path = DEFAULT_SCHEMA_PATH,
    ) -> Path:
        """Valida e salva as variáveis em JSON UTF-8."""
        payload = self.to_dict()
        validate_variables_data(payload, schema_path=schema_path)
        path = Path(file_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as file:
            json.dump(payload, file, ensure_ascii=False, indent=2)
        return path

    @classmethod
    def load(
        cls,
        file_path: Path | str,
        schema_path: Path = DEFAULT_SCHEMA_PATH,
    ) -> VariableStore:
        """Carrega e valida um arquivo JSON de variáveis em UTF-8."""
        path = Path(file_path)
        with path.open("r", encoding="utf-8") as file:
            data = json.load(file)
        validate_variables_data(data, schema_path=schema_path)
        return cls(data)
