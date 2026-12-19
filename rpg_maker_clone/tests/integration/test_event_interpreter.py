"""Testes de integração headless para o interpretador sequencial de eventos."""

from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

from core.variables import VariableStore
from runtime.events import EventInterpreter


def test_event_interpreter_executes_only_satisfied_page() -> None:
    store = VariableStore()
    store.create("tem_chave", "bool", True)
    store.create("ouro", "int", 10)

    event = {
        "id": "npc_tesouro",
        "sprite": "npc.png",
        "position": [2, 3],
        "direction": "down",
        "move_route": ["up", "right"],
        "pages": [
            {
                "condition": {"variable": "tem_chave", "operator": "==", "value": False},
                "commands": [
                    {"type": "set_variable", "variable": "ouro", "value": 999},
                    {"type": "show_message", "text": "Página errada"},
                ],
            },
            {
                "condition": {"variable": "tem_chave", "operator": "==", "value": True},
                "commands": [
                    {"type": "add_variable", "variable": "ouro", "value": 25},
                    {"type": "show_message", "text": "Você recebeu ouro!"},
                    {"type": "move", "direction": "left", "steps": 2},
                    {"type": "wait", "seconds": 0.5},
                ],
            },
        ],
    }

    interpreter = EventInterpreter()
    result = interpreter.execute(event, store)

    assert result.executed_page_index == 1
    assert result.executed_commands == 4
    assert store.get("ouro") == 35
    assert result.messages == ["Você recebeu ouro!"]
    assert result.moves == [{"direction": "left", "steps": 2}]
    assert result.waited_seconds == 0.5
