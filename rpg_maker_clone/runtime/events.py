"""Interpretador sequencial de eventos e avaliação de condições no runtime."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from core.variables import VariableStore
from runtime.watchdogs import EventLoopWatchdog, VariableIntegrityWatchdog


@dataclass
class EventExecutionResult:
    """Resultado da execução sequencial de uma página de evento."""

    executed_page_index: int | None = None
    messages: list[str] = field(default_factory=list)
    moves: list[dict[str, Any]] = field(default_factory=list)
    waited_seconds: float = 0.0
    executed_commands: int = 0


def evaluate_condition(
    condition: dict[str, Any] | None,
    variables: VariableStore,
) -> bool:
    """Avalia uma condição de página contra o estado atual das variáveis."""
    if not condition:
        return True

    var_name = condition.get("variable")
    if not var_name:
        return True

    try:
        current = variables.get(var_name)
    except KeyError:
        return False

    operator = condition.get("operator", "==")
    expected = condition.get("value")

    if operator == "==":
        return bool(current == expected)
    if operator == "!=":
        return bool(current != expected)
    if operator == ">":
        return bool(current > expected)
    if operator == ">=":
        return bool(current >= expected)
    if operator == "<":
        return bool(current < expected)
    if operator == "<=":
        return bool(current <= expected)

    raise ValueError(f"Operador de condição não suportado: {operator!r}.")


def select_active_page(
    event_data: dict[str, Any],
    variables: VariableStore,
) -> tuple[int, dict[str, Any]] | None:
    """Retorna o índice e os dados da primeira página cuja condição for satisfeita."""
    for index, page in enumerate(event_data.get("pages", [])):
        if evaluate_condition(page.get("condition"), variables):
            return (index, page)
    return None


class EventInterpreter:
    """Executa sequencialmente os comandos JSON da página ativa de um evento."""

    def execute(
        self,
        event_data: dict[str, Any],
        variables: VariableStore,
        loop_watchdog: EventLoopWatchdog | None = None,
        integrity_watchdog: VariableIntegrityWatchdog | None = None,
    ) -> EventExecutionResult:
        """Avalia as páginas e executa apenas a página com condição satisfeita."""
        if integrity_watchdog is not None:
            integrity_watchdog.check(variables)

        result = EventExecutionResult()
        selected = select_active_page(event_data, variables)
        if selected is None:
            return result

        page_index, page = selected
        result.executed_page_index = page_index

        if loop_watchdog is not None:
            loop_watchdog.reset()

        for command in page.get("commands", []):
            if loop_watchdog is not None:
                loop_watchdog.tick()

            cmd_type = command.get("type")
            if cmd_type == "set_variable":
                variables.set(command["variable"], command["value"])
            elif cmd_type == "add_variable":
                var_name = command["variable"]
                current = variables.get(var_name)
                variables.set(var_name, current + command["value"])
            elif cmd_type == "show_message":
                result.messages.append(str(command.get("text", "")))
            elif cmd_type == "move":
                result.moves.append(
                    {
                        "direction": command.get("direction", "down"),
                        "steps": int(command.get("steps", 1)),
                    }
                )
            elif cmd_type == "wait":
                result.waited_seconds += float(command.get("seconds", 0.0))
            else:
                raise ValueError(f"Tipo de comando não suportado: {cmd_type!r}.")

            if integrity_watchdog is not None:
                integrity_watchdog.check(variables)

            result.executed_commands += 1

        return result
