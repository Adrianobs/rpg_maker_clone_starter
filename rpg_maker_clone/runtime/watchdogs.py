"""Watchdogs de segurança para o motor de execução (runtime)."""

from __future__ import annotations

from core.variables import VariableStore, validate_variables_data


class WatchdogViolation(RuntimeError):
    """Exceção levantada quando um limite de segurança do runtime é violado."""


class EventLoopWatchdog:
    """Monitora a quantidade de passos executados por um evento para evitar loops infinitos."""

    def __init__(self, max_steps: int = 1000) -> None:
        if max_steps < 1:
            raise ValueError("max_steps deve ser maior ou igual a 1.")
        self.max_steps = max_steps
        self._steps = 0

    def reset(self) -> None:
        """Reinicia o contador de passos."""
        self._steps = 0

    def tick(self) -> None:
        """Registra um passo de execução e levanta WatchdogViolation se exceder o limite."""
        self._steps += 1
        if self._steps > self.max_steps:
            raise WatchdogViolation(
                f"Limite de passos de evento excedido ({self._steps} > {self.max_steps})."
            )

    @property
    def steps(self) -> int:
        """Retorna a quantidade de passos registrados desde o último reset."""
        return self._steps


class RenderFrameWatchdog:
    """Detecta travamentos de renderização quando o tempo entre quadros excede o limite."""

    def __init__(self, max_frame_stall_seconds: float = 2.0) -> None:
        if max_frame_stall_seconds <= 0.0:
            raise ValueError("max_frame_stall_seconds deve ser maior que zero.")
        self.max_frame_stall_seconds = float(max_frame_stall_seconds)
        self._last_frame_time: float | None = None

    def mark_frame(self, now: float) -> None:
        """Atualiza o instante do último quadro renderizado."""
        self._last_frame_time = float(now)

    def check(self, now: float) -> None:
        """Verifica se houve travamento desde o último quadro registrado."""
        if self._last_frame_time is None:
            self._last_frame_time = float(now)
            return
        elapsed = float(now) - self._last_frame_time
        if elapsed > self.max_frame_stall_seconds:
            raise WatchdogViolation(
                f"Travamento de renderização detectado ({elapsed:.3f}s > "
                f"{self.max_frame_stall_seconds:.3f}s)."
            )


class VariableIntegrityWatchdog:
    """Valida se o estado das variáveis tipadas permanece compatível com o schema e tipos."""

    def check(self, store: VariableStore) -> None:
        """Verifica integridade de schema e tipos das variáveis armazenadas."""
        try:
            data = store.to_dict()
            validate_variables_data(data)
        except Exception as exc:
            raise WatchdogViolation(f"Estado de variáveis corrompido: {exc}") from exc
