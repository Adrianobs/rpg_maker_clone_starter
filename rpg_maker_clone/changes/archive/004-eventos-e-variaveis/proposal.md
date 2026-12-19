# Proposal 004: Eventos e Variáveis

## Objetivo
Implementar o sistema completo de eventos no-code e variáveis tipadas globais, conectando a edição visual no `editor/` (`PySide6`) ao interpretador sequencial de comandos e avaliação de condições no `runtime/` (`pygame-ce`).

## Escopo
- Modo de edição de eventos sobreposto às camadas do mapa no `editor/map_canvas.py`.
- Inspetor visual de propriedades do evento (sprite, posição inicial, direção e rotas de movimento manual).
- Editor de páginas condicionais e construtor visual de comandos no-code em JSON (sem código embutido).
- Interface de gerenciamento global de variáveis tipadas integrada a `core/variables.py` (criar, nomear, tipar e filtrar).
- Interpretador sequencial de comandos e avaliação de condições em `runtime/events.py`.
- Testes automatizados em `tests/unit/`, `tests/integration/` (headless) e `tests/ui/` (`pytest-qt`).

## Fora de escopo
- Scripting em linguagem textual (Python/Lua/JS) dentro de eventos.
- Execução gráfica de diálogos avançados ou cutscenes complexas.
