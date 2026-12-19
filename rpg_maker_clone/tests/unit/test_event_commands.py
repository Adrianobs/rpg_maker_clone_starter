"""Testes unitários para comandos no-code de eventos e avaliação de condições."""

from __future__ import annotations

import pytest

from core.variables import VariableStore
from editor.event_inspector import default_event, parse_literal_value
from editor.variables_dialog import format_variable_value, parse_variable_value
from runtime.events import evaluate_condition, select_active_page


def test_parse_literal_value_infers_json_types() -> None:
    assert parse_literal_value("42") == 42
    assert parse_literal_value("3.5") == 3.5
    assert parse_literal_value("true") is True
    assert parse_literal_value("[1, 2]") == [1, 2]
    assert parse_literal_value("chave") == "chave"
    assert parse_literal_value("") == ""


def test_parse_and_format_variable_values() -> None:
    assert parse_variable_value("int", "10") == 10
    assert parse_variable_value("float", "2.5") == 2.5
    assert parse_variable_value("str", "heroi") == "heroi"
    assert parse_variable_value("bool", "true") is True
    assert parse_variable_value("bool", "false") is False
    assert parse_variable_value("list", '[1, "a"]') == [1, "a"]

    assert format_variable_value(True) == "true"
    assert format_variable_value([1, 2]) == "[1, 2]"
    assert format_variable_value(10) == "10"


def test_evaluate_condition_operators() -> None:
    store = VariableStore()
    store.create("ouro", "int", 100)

    assert evaluate_condition(None, store) is True
    assert evaluate_condition({"variable": "ouro", "operator": "==", "value": 100}, store) is True
    assert evaluate_condition({"variable": "ouro", "operator": "!=", "value": 50}, store) is True
    assert evaluate_condition({"variable": "ouro", "operator": ">", "value": 50}, store) is True
    assert evaluate_condition({"variable": "ouro", "operator": ">=", "value": 100}, store) is True
    assert evaluate_condition({"variable": "ouro", "operator": "<", "value": 150}, store) is True
    assert evaluate_condition({"variable": "ouro", "operator": "<=", "value": 100}, store) is True
    assert evaluate_condition({"variable": "inexistente", "operator": "==", "value": 1}, store) is False

    with pytest.raises(ValueError, match="Operador"):
        evaluate_condition({"variable": "ouro", "operator": "~", "value": 1}, store)


def test_select_active_page_and_default_event() -> None:
    store = VariableStore()
    store.create("tem_chave", "bool", True)

    event = default_event(event_id="bau_1", x=3, y=4)
    event["pages"] = [
        {
            "condition": {"variable": "tem_chave", "operator": "==", "value": False},
            "commands": [{"type": "show_message", "text": "Trancado."}],
        },
        {
            "condition": {"variable": "tem_chave", "operator": "==", "value": True},
            "commands": [{"type": "show_message", "text": "Aberto!"}],
        },
    ]

    selected = select_active_page(event, store)
    assert selected is not None
    index, page = selected
    assert index == 1
    assert page["commands"][0]["text"] == "Aberto!"
