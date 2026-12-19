# Tasks 005: Teste Rápido e Watchdogs

Cada tarefa deve ser executada em uma sessão pequena e independente.

## Tarefa 1: Implementar watchdogs no runtime
- Criar `runtime/watchdogs.py` com `WatchdogViolation`, `EventLoopWatchdog`, `RenderFrameWatchdog` e `VariableIntegrityWatchdog`.
- Atualizar `runtime/__init__.py` para exportar os novos símbolos.
- Validar:
  - `<PYTHON_VENV> scripts/check_architecture.py`
  - `<PYTHON_VENV> -m ruff check .`

## Tarefa 2: Integrar watchdogs ao interpretador de eventos
- Estender `runtime/events.py` para aceitar opcionalmente `EventLoopWatchdog` e `VariableIntegrityWatchdog` em `EventInterpreter.execute()`.
- Validar:
  - `<PYTHON_VENV> scripts/check_architecture.py`
  - `<PYTHON_VENV> -m ruff check .`

## Tarefa 3: Adicionar modo de teste rápido na MainWindow
- Estender `editor/main_window.py` com ação **Teste Rápido** e método `launch_quick_test()` que salva mapa/variáveis em JSON UTF-8 e inicia `runtime/` via `subprocess.Popen`.
- Validar:
  - `<PYTHON_VENV> scripts/check_architecture.py`
  - `<PYTHON_VENV> -m ruff check .`

## Tarefa 4: Testes automatizados (unit, integration e ui)
- Criar `tests/unit/test_watchdogs.py`, `tests/integration/test_runtime_watchdogs.py` (headless) e `tests/ui/test_quick_test_ui.py` (`pytest-qt`).
- Validar:
  - `<PYTHON_VENV> -m pytest`
  - `<PYTHON_VENV> scripts/check_architecture.py`
  - `<PYTHON_VENV> -m ruff check .`
