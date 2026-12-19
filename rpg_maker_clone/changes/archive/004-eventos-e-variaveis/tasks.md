# Tasks 004: Eventos e Variáveis

Cada tarefa deve ser executada em uma sessão pequena e independente.

## Tarefa 1: Gerenciador global de variáveis tipadas no editor
- Criar `editor/variables_dialog.py` integrando com `core/variables.py` para criar, nomear, tipar e filtrar variáveis.
- Validar:
  - `<PYTHON_VENV> scripts/check_architecture.py`
  - `<PYTHON_VENV> -m ruff check .`

## Tarefa 2: Inspetor visual de evento e construtor no-code de páginas/comandos
- Criar `editor/event_inspector.py` com sprite, posição inicial, direção, rota de movimento manual, páginas condicionais e construtor visual de comandos JSON.
- Validar:
  - `<PYTHON_VENV> scripts/check_architecture.py`
  - `<PYTHON_VENV> -m ruff check .`

## Tarefa 3: Modo de edição de eventos no MapCanvas e integração na MainWindow
- Estender `editor/map_canvas.py` com modo de eventos sobreposto às camadas do mapa.
- Integrar `VariablesDialog` e `EventInspector` em `editor/main_window.py`.
- Validar:
  - `<PYTHON_VENV> scripts/check_architecture.py`
  - `<PYTHON_VENV> -m ruff check .`

## Tarefa 4: Interpretador sequencial de eventos e condicionais no runtime
- Criar `runtime/events.py` com avaliação de condições e execução sequencial da lista de comandos JSON sobre o estado das variáveis.
- Atualizar `runtime/__init__.py` se necessário para exportar os novos símbolos.
- Validar:
  - `<PYTHON_VENV> scripts/check_architecture.py`
  - `<PYTHON_VENV> -m ruff check .`

## Tarefa 5: Testes automatizados (unit, integration e ui)
- Criar `tests/unit/test_event_commands.py`, `tests/integration/test_event_interpreter.py` (headless) e `tests/ui/test_events_and_variables_ui.py` (`pytest-qt`).
- Validar:
  - `<PYTHON_VENV> -m pytest`
  - `<PYTHON_VENV> scripts/check_architecture.py`
  - `<PYTHON_VENV> -m ruff check .`
