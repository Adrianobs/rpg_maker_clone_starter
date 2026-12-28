# Tasks: 022-motor-autotile-e-ferramentas

- [ ] **T1 — Evoluir `core/autotile.py` para bitmask 8-vizinhos (ortogonais + diagonais/cantos internos):**
  - Implementar cálculo de máscara 8-vizinhos (diagonais condicionadas aos dois ortogonais adjacentes) e tabela canônica de mapeamento de variantes (`0..46` em `AUTOTILE_STRIDE = 48`), mantendo isolamento estrito por `terrain_index`, proteção contra tiles comuns `< AUTOTILE_ID_BASE` e fallback seguro para máscara cardinal (`0..15`) em folhas legadas.
- [ ] **T2 — Implementar helpers puros em lote em `core/autotile.py`:**
  - Criar função pura de aplicação em lote para formas geométricas (rasteriza todas as células primeiro -> recalcula bitmasks da forma e vizinhos 8-vizinhos afetados) e função pura de remoção com recálculo de vizinhos 8-vizinhos para a borracha, retornando as diferenças `(x, y, old_val, new_val)` para o `UndoRedoStack`.
- [ ] **T3 — Integrar borracha com recálculo de vizinhos no `editor/`:**
  - Atualizar a borracha no canvas (clique simples, arraste contínuo e `Shift` + arraste retangular) para recalcular vizinhos ortogonais e diagonais de autotile afetados, agrupando tudo (células apagadas + vizinhos recalculados) em uma única operação no `UndoRedoStack` e mantendo bloqueio em camada travada.
- [ ] **T4 — Integrar ferramentas geométricas em lote com autotile no `editor/`:**
  - Atualizar `rectangle`, `circle`, `triangle` e `polygon` no canvas para usar a rasterização em lote quando o modo `Autotile` estiver ativo com tile `>= AUTOTILE_ID_BASE`, mantendo uma única operação no `UndoRedoStack` e sincronizando `minimap`.
- [ ] **T5 — Atualizar `scripts/generate_default_tileset.py`, regenerar `autotile_padrao.png` e alinhar recorte no `editor/` e `runtime/`:**
  - Gerar as variantes de cantos internos/diagonais em 32×32 RGBA no layout vertical de 4 colunas e garantir que `editor/` e `runtime/` usem o helper de `core/autotile.py` com fallback seguro para folhas legadas de 16 variantes.
- [ ] **T6 — Adicionar testes unitários em `tests/unit/test_autotile.py`:**
  - Cobrir bitmask 8-vizinhos e cantos internos, isolamento entre terrenos/tiles comuns, borracha recalculando vizinhos (clique, arraste e retângulo) e formas geométricas (`rectangle`, `circle`, `triangle`, `polygon`) em lote com `UndoRedoStack`.
- [ ] **T7 — Adicionar testes reais de UI em `tests/ui/test_autotile_tools_ui.py`:**
  - Instanciar `EditorMainWindow()` com `pytest-qt` simulando interações reais de mouse/teclado para borracha (clique, arraste contínuo e `Shift` + retângulo) e formas geométricas (`rectangle`, `circle`, `triangle`, `polygon`) com autotile, validando undo/redo e sincronização de `canvas`, `minimap`, `layer_panel` e `event_inspector`.
- [ ] **T8 — Atualizar specs vivas e validar tudo:**
  - Aplicar `spec_delta.md` em `specs/capacidades/core_dados/spec.md`, `specs/capacidades/ferramentas_desenho/spec.md` e `specs/capacidades/editor_interface/spec.md`.
  - Executar `<PYTHON_VENV> scripts/verify_all.py` e garantir que `check_architecture.py`, `ruff check .` e `pytest` passem sem erros.
  - Mover `changes/022-motor-autotile-e-ferramentas/` para `changes/archive/` ao concluir a implementação.
