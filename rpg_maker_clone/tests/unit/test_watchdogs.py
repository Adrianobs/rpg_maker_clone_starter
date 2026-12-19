"""Testes unitários para os watchdogs de segurança do runtime."""

from __future__ import annotations

import pytest

from core.variables import VariableStore
from runtime.watchdogs import (
    EventLoopWatchdog,
    RenderFrameWatchdog,
    VariableIntegrityWatchdog,
    WatchdogViolation,
)


def test_event_loop_watchdog_raises_when_limit_exceeded() -> None:
    watchdog = EventLoopWatchdog(max_steps=3)
    watchdog.tick()
    watchdog.tick()
    watchdog.tick()
    assert watchdog.steps == 3

    with pytest.raises(WatchdogViolation, match="Limite de passos"):
        watchdog.tick()


def test_event_loop_watchdog_reset() -> None:
    watchdog = EventLoopWatchdog(max_steps=2)
    watchdog.tick()
    watchdog.tick()
    watchdog.reset()
    assert watchdog.steps == 0
    watchdog.tick()
    assert watchdog.steps == 1


def test_render_frame_watchdog_detects_stall() -> None:
    watchdog = RenderFrameWatchdog(max_frame_stall_seconds=1.5)
    watchdog.mark_frame(10.0)
    watchdog.check(11.0)
    watchdog.check(11.5)

    with pytest.raises(WatchdogViolation, match="Travamento de renderização"):
        watchdog.check(11.6)


def test_variable_integrity_watchdog_valid_and_corrupted() -> None:
    store = VariableStore()
    store.create("ouro", "int", 10)
    store.create("ativo", "bool", True)
    watchdog = VariableIntegrityWatchdog()

    watchdog.check(store)

    # Corrupção simulada diretamente na estrutura interna
    store._data["ouro"]["valor"] = "invalido"
    with pytest.raises(WatchdogViolation, match="corrompido"):
        watchdog.check(store)
