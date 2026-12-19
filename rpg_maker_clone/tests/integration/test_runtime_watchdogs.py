"""Testes de integração headless para watchdogs no EventInterpreter."""

from __future__ import annotations

import pytest

from core.variables import VariableStore
from runtime.events import EventInterpreter
from runtime.watchdogs import (
    EventLoopWatchdog,
    VariableIntegrityWatchdog,
    WatchdogViolation,
)


def test_event_interpreter_stops_on_loop_watchdog_violation() -> None:
    store = VariableStore()
    store.create("contador", "int", 0)
    event_data = {
        "pages": [
            {
                "commands": [
                    {"type": "add_variable", "variable": "contador", "value": 1},
                    {"type": "add_variable", "variable": "contador", "value": 1},
                    {"type": "add_variable", "variable": "contador", "value": 1},
                ]
            }
        ]
    }
    interpreter = EventInterpreter()
    loop_watchdog = EventLoopWatchdog(max_steps=2)

    with pytest.raises(WatchdogViolation):
        interpreter.execute(event_data, store, loop_watchdog=loop_watchdog)

    assert store.get("contador") == 2


def test_event_interpreter_checks_variable_integrity() -> None:
    store = VariableStore()
    store.create("chave", "bool", False)
    store._data["chave"]["valor"] = 123

    event_data = {
        "pages": [
            {
                "commands": [
                    {"type": "show_message", "text": "Olá"},
                ]
            }
        ]
    }
    interpreter = EventInterpreter()
    integrity_watchdog = VariableIntegrityWatchdog()

    with pytest.raises(WatchdogViolation):
        interpreter.execute(event_data, store, integrity_watchdog=integrity_watchdog)
