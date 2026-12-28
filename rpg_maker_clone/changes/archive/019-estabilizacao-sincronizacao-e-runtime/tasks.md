# Tasks: 019-estabilizacao-sincronizacao-e-runtime

## 1. Consolidação no `core/` (sem dependências de UI/pygame)
- [x] Consolidar `DEFAULT_LAYER_SPECS` como fonte única em `core/map_data.py`.
- [x] Consolidar resolução de caminhos relativos de PNG (`tileset_path`, `autotile_path`, `tileset_id`) usando `pathlib.Path` em `core/tileset.py`.
- [x] Garantir helper puro de célula passável para spawn (`0`, `LVL 0`, direcionais passáveis vs `1`/`LVL BLK`) em `core/collision.py`.
- [x] Blindar `core/autotile.py` para que tiles comuns `0..31` (`< AUTOTILE_ID_BASE`) não acionem fallback legado `TERRAIN_BASE_TILE_IDS`.

## 2. Colisão direcional real e spawn no `runtime/`
- [x] Conectar `move_with_map_collision` no loop principal de `runtime/__main__.py`.
- [x] Atualizar `_find_spawn_position` em `runtime/__main__.py` para usar o helper puro de `core/collision.py` (aceitando `0`, `LVL 0` e direcionais passáveis).
- [x] Atualizar `runtime/tileset.py` para reutilizar o resolvedor centralizado de caminhos de PNG em `core/tileset.py`.

## 3. Estabilização de estado, tilesets e eventos no `editor/`
- [x] Garantir sincronização permanente entre `self.maps[self.active_map_id]`, `canvas.map_data`, `minimap`, `layer_panel` e `event_inspector` em `editor/main_window.py` (especialmente antes/depois de `configure_map`, `switch_active_map` e redimensionamento).
- [x] Limpar/isolar `canvas.history` em `switch_active_map()` e invocar `event_inspector.flush_pending_edits()` antes de trocar, redimensionar ou reconfigurar mapas.
- [x] Preservar `tileset_path` e `autotile_path` ao sair do modo `Editar Colisão`, em `_reload_tileset_if_needed()` (undo/redo) e em `load_tileset_file()`.
- [x] Limpar `canvas.selected_event_cell` ao trocar de camada ou sair do Modo Eventos em `editor/main_window.py` e `editor/map_canvas.py`.
- [x] Garantir em `editor/map_canvas.py` que `Autotile` ligado com tile comum `0..31` pinte o tile comum sem acionar bitmask legado.
- [x] Remover/unificar ações e diálogos legados redundantes com `MapConfigDialog` e reutilizar `DEFAULT_LAYER_SPECS` e o resolvedor de caminhos PNG de `core/` em `editor/`.

## 4. Testes automatizados (`unit`, `integration`, `ui`)
- [x] Adicionar/atualizar testes unitários em `tests/unit/test_autotile_vertical.py`, `tests/unit/test_directional_collision.py` e `tests/unit/test_tileset.py`.
- [x] Adicionar/atualizar testes de integração em `tests/integration/test_directional_collision_runtime.py` cobrindo `move_with_map_collision` e `_find_spawn_position` em `runtime/__main__.py`.
- [x] Adicionar/atualizar testes de UI em `tests/ui/test_map_tree_ui.py`, `tests/ui/test_collision_palette_ui.py`, `tests/ui/test_event_context_menu.py` e `tests/ui/test_resize_map_ui.py` validando sincronização entre painéis, preservação de `tileset_path`/`autotile_path`, limpeza de `selected_event_cell` e `Delete`.

## 5. Specs vivas e validação final
- [x] Atualizar as specs vivas em `specs/capacidades/core_dados/spec.md`, `specs/capacidades/editor_interface/spec.md` e `specs/capacidades/runtime_navegacao/spec.md` conforme `spec_delta.md`.
- [x] Executar `<PYTHON_VENV> scripts/verify_all.py` (arquitetura, ruff e pytest completos) sem erros.
- [ ] Marcar `019-estabilizacao-sincronizacao-e-runtime` como `(Concluído)` em `docs/BACKLOG.md` e mover `changes/019-estabilizacao-sincronizacao-e-runtime/` para `changes/archive/`.
