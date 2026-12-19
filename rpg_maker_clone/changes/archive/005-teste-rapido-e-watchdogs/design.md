# Design 005: Teste Rápido e Watchdogs

## Arquitetura e Fronteiras
Seguindo `docs/ARCHITECTURE.md`:
- `runtime/watchdogs.py`: importa apenas biblioteca padrão e `core/variables.py` (sem PySide6).
- `runtime/events.py`: opcionalmente integra com `EventLoopWatchdog` para abortar execuções acima do limite de passos.
- `editor/main_window.py`: salva mapa/variáveis via `pathlib.Path` (`encoding="utf-8"`) e dispara `runtime/` apenas via `subprocess.Popen` em processo isolado, sem importar `runtime/` diretamente.

## Componentes Planejados

### 1. `runtime/watchdogs.py`
- `WatchdogViolation(RuntimeError)`: exceção levantada quando um watchdog detecta violação.
- `EventLoopWatchdog`: controla número máximo de comandos/iterações por execução de evento (`max_steps`).
- `RenderFrameWatchdog`: mede intervalo entre quadros com `time.monotonic()` e detecta travamento acima de `max_frame_stall_seconds`.
- `VariableIntegrityWatchdog`: valida `VariableStore.to_dict()` com `validate_variables_data()` para detectar corrupção de tipos/valores.

### 2. Teste rápido em `editor/main_window.py`
- Método `launch_quick_test(output_dir: Path | None = None)`:
  - Salva o mapa atual (`map_data`) e as variáveis (`variable_store`) em JSON UTF-8.
  - Inicia `sys.executable -m runtime --map <caminho_mapa> --variables <caminho_variaveis>` via `subprocess.Popen`.
  - Retorna o objeto de processo (ou permite injeção de launcher nos testes UI).
- Ação **Teste Rápido** na `QToolBar`.

### 3. Estratégia de Testes
- `tests/unit/test_watchdogs.py`: testes unitários dos três watchdogs (`EventLoopWatchdog`, `RenderFrameWatchdog`, `VariableIntegrityWatchdog`).
- `tests/integration/test_runtime_watchdogs.py`: teste headless integrando `EventInterpreter` com `EventLoopWatchdog` e `VariableIntegrityWatchdog`.
- `tests/ui/test_quick_test_ui.py`: teste `pytest-qt` simulando clique em **Teste Rápido**, verificando gravação UTF-8 e chamada ao subprocesso isolado (com mock/launcher injetado para não abrir janela externa).
