"""Loop principal com passo fixo (fixed timestep) para o runtime pygame-ce."""

from __future__ import annotations

from collections.abc import Callable

import pygame

UpdateCallback = Callable[[float], None]
RenderCallback = Callable[[pygame.Surface], None]
EventCallback = Callable[[pygame.event.Event], None]


class FixedTimestepLoop:
    """Controla a execução do jogo com passo fixo e separação entre update e render."""

    def __init__(
        self,
        update_fn: UpdateCallback | None = None,
        render_fn: RenderCallback | None = None,
        fixed_dt: float = 1.0 / 60.0,
        max_frame_dt: float = 0.25,
    ) -> None:
        if fixed_dt <= 0.0:
            raise ValueError("fixed_dt deve ser maior que zero.")
        if max_frame_dt <= 0.0:
            raise ValueError("max_frame_dt deve ser maior que zero.")

        self._update_fn = update_fn
        self._render_fn = render_fn
        self.fixed_dt = fixed_dt
        self.max_frame_dt = max_frame_dt
        self.accumulator = 0.0
        self.step_count = 0
        self.running = False

    def update(self, dt: float) -> None:
        """Atualiza o estado do jogo usando um único passo fixo ``dt``."""
        if self._update_fn is not None:
            self._update_fn(dt)

    def render(self, surface: pygame.Surface) -> None:
        """Renderiza o estado atual na superfície fornecida."""
        if self._render_fn is not None:
            self._render_fn(surface)

    def advance(self, dt: float) -> int:
        """Acumula ``dt`` e executa ``update(fixed_dt)`` para cada passo completo.

        Retorna a quantidade de passos fixos executados nesta chamada.
        """
        if dt <= 0.0:
            return 0

        clamped_dt = min(dt, self.max_frame_dt)
        self.accumulator += clamped_dt

        steps = 0
        # Tolerância pequena evita perda de passo por arredondamento binário.
        epsilon = 1e-12
        while self.accumulator + epsilon >= self.fixed_dt:
            self.update(self.fixed_dt)
            self.accumulator = max(0.0, self.accumulator - self.fixed_dt)
            self.step_count += 1
            steps += 1

        return steps

    def tick(self, surface: pygame.Surface, dt: float) -> int:
        """Executa a atualização por passo fixo e depois renderiza o quadro."""
        steps = self.advance(dt)
        self.render(surface)
        return steps

    def stop(self) -> None:
        """Interrompe o loop principal em execução."""
        self.running = False

    def run(
        self,
        surface: pygame.Surface,
        on_event: EventCallback | None = None,
        max_frames: int | None = None,
    ) -> None:
        """Inicia o loop principal usando ``pygame.time.Clock`` para calcular ``dt``."""
        clock = pygame.time.Clock()
        self.running = True
        frames = 0

        while self.running:
            dt = clock.tick() / 1000.0

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                if on_event is not None:
                    on_event(event)

            if not self.running:
                break

            self.tick(surface, dt)
            frames += 1

            if max_frames is not None and frames >= max_frames:
                self.running = False
