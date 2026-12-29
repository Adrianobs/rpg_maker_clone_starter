# Design: 025-correcao-balde-autotile-em-lote

## Arquivos a Criar / Alterar
- `core/drawing_tools.py`: ajustar `apply_bucket` (ou adicionar suporte explícito a retorno/identificação da região conectada) para permitir que o preenchimento com autotile primeiro encontre e preencha toda a região conectada na matriz lógica sem aplicar bitmask célula a célula.
- `core/autotile.py`: reutilizar ou estender a operação pura em lote (seguindo o mesmo padrão usado para formas geométricas na mudança `022`) para:
  1. identificar/receber o conjunto de células da região conectada do balde;
  2. gravar primeiro o tile base do terreno de autotile em todas as células da região;
  3. recalcular o bitmask de 8 vizinhos (ortogonais + diagonais) para todas as células preenchidas e todos os vizinhos afetados do mesmo `terrain_index`;
  4. retornar o conjunto completo de alterações `(x, y, old_tile, new_tile)` para registro único no `UndoRedoStack`.
- `editor/map_canvas.py`: atualizar o fluxo da ferramenta Balde (`bucket`) para detectar quando o tile ativo é um autotile (`tile_id >= AUTOTILE_ID_BASE`), executar o flood fill em lote em vez de preencher/recalcular célula a célula, registrar todas as mudanças (região + vizinhos) em uma única entrada do `UndoRedoStack`, respeitar camadas travadas e notificar atualização do canvas/minimapa.
- `tests/unit/test_autotile.py` e/ou `tests/unit/test_drawing_tools.py`: adicionar testes unitários cobrindo:
  - flood fill em área fechada (ex.: 3×3 ou 4×4 cercada por outro tile) verificando que o centro recebe bitmask completo (todas as conexões) e as bordas/cantos recebem máscaras externas coerentes;
  - conexão correta com tiles já existentes do mesmo terreno nas bordas da região preenchida;
  - isolamento de terrenos diferentes e tiles comuns;
  - retorno completo das alterações para desfazer em passo único no `UndoRedoStack`.
- `tests/ui/test_editor_ui.py` (ou novo arquivo `tests/ui/test_bucket_autotile_ui.py`): adicionar teste real de UI com `pytest-qt` que instancia `EditorMainWindow()`, seleciona um autotile na paleta unificada, seleciona a ferramenta Balde, clica em uma área vazia/cercada no canvas via `qtbot.mouseClick`, valida as máscaras calculadas na matriz da camada ativa, verifica sincronização com o minimapa e valida que um único `Ctrl+Z` reverte toda a operação.
- `specs/capacidades/ferramentas_desenho/spec.md` e `specs/capacidades/editor_interface/spec.md`: incorporar o delta de requisitos após a implementação.

## Contratos e Schemas
- **Schemas afetados:** Nenhum. O formato JSON de `schemas/map.schema.json` e `schemas/project.schema.json` permanece inalterado.
- **Fronteiras de camada impactadas:**
  - `core/` (`core/drawing_tools.py`, `core/autotile.py`): mantém lógica 100% pura (sem importar PySide6 ou pygame).
  - `editor/` (`editor/map_canvas.py`): consome as funções puras de `core/` e orquestra `UndoRedoStack` e repintura/sincronização dos painéis.
  - `runtime/`: sem alterações.

## Riscos e Regressão
- **Loop infinito no flood fill com autotile:** se a célula clicada já pertencer ao mesmo terreno de autotile que está sendo pintado (mesmo `terrain_index`, mesmo que com variante/bitmask diferente), o flood fill deve evitar reprocessamento infinito e/ou encerrar sem alterações redundantes.
- **Regressão em tiles comuns:** quando `0 <= tile_id < AUTOTILE_ID_BASE`, `apply_bucket` deve preservar exatamente o comportamento existente, sem disparar recálculo de bitmask nem alterar vizinhos fora da região conectada.
- **Undo/Redo incompleto:** esquecer de incluir os vizinhos recalculados (ortogonais e diagonais do mesmo terreno) no lote enviado ao `UndoRedoStack` deixaria bordas corrompidas após `Ctrl+Z`. Todas as células modificadas (região + vizinhos) precisam integrar o mesmo comando de histórico.
- **Sincronização de painéis:** após aplicar o balde e após `Ctrl+Z` / `Ctrl+Y`, `canvas`, `minimap`, `layer_panel` e `event_inspector` devem permanecer sincronizados na mesma referência de `map_data`.
