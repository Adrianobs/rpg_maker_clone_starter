# Design: 013-revisao-e-estabilizacao

## Causa Raiz por Componente e Estratégia de Correção

### 1. `core/map_data.py` e `core/drawing_tools.py` (Camada Pura de Dados)
- **Causa raiz (`tileset_id` e eventos fora de borda no resize):**
  - `create_map()` usava `tileset_id: str = "default"`, enquanto o asset real gerado em `assets/tilesets/` é `tileset_padrao.png` (`DEFAULT_TILESET_ID`).
  - `resize_map()` recortava `camadas` e `colisao` ao reduzir dimensões, mas mantinha `eventos` com `position` fora de `[0..nova_largura-1, 0..nova_altura-1]`.
- **Correção em `core/map_data.py`:**
  - Usar `DEFAULT_TILESET_ID` (`"tileset_padrao"`) como padrão de `tileset_id` em `create_map()`.
  - Em `resize_map()`, manter imutabilidade do dicionário de entrada (`deepcopy`), normalizar `colisao` linha a linha e filtrar `eventos` cujas coordenadas fiquem fora dos novos limites.
- **Causa raiz (histórico sem suporte a colisão e resize, e falta de linha contínua pública):**
  - `UndoRedoStack` aceitava apenas `CellChange` de camadas de tiles; `resize_active_map` chamava `history.clear()` (destruindo o histórico) e edições de colisão não podiam ser desfeitas.
- **Correção em `core/drawing_tools.py`:**
  - Adicionar `CollisionChange(x, y, old_value, new_value)` e `MapSnapshotChange(before, after)` ao `UndoRedoStack` (`push` aceita `CellChange | CollisionChange` e novo método `push_snapshot(before, after)` muta `map_data` in-place no `undo`/`redo` preservando referências externas ao dicionário).
  - Expor `bresenham_line(x0, y0, x1, y1)` publicamente para interpolação contínua de traços de mouse no editor sem duplicar geometria na UI.

### 2. `runtime/__main__.py` e `runtime/tileset.py` (Motor `pygame-ce`)
- **Causa raiz:**
  - `EditorMainWindow.launch_quick_test()` invocava `sys.executable -m runtime --map ... --variables ...`, mas o pacote `runtime/` não possuía `__main__.py`. Além disso, `resolve_tileset_path` relativo falhava se o processo fosse iniciado fora da raiz do repositório.
- **Correção:**
  - Criar `runtime/__main__.py` (sem importar `editor` nem `PySide6`), com CLI `argparse` (`--map`, `--variables`, `--max-frames`), carregando `load_map` e `VariableStore`, resolvendo o PNG do tileset relativo ao diretório do mapa ou à raiz do projeto, montando obstáculos de `collision_matrix_to_obstacles`, executando `FixedTimestepLoop` + `move_with_collision` + `LayeredRenderer` (5 camadas sem overlay de colisão) + `EventInterpreter` com watchdogs.
  - Em `runtime/tileset.py`, tentar fallback para a raiz do repositório quando um caminho relativo `assets/tilesets/...` não existir no `cwd` atual (mantendo fallback visual seguro quando o arquivo realmente não existir).

### 3. `editor/map_canvas.py`, `editor/main_window.py`, `editor/minimap.py`, `editor/layer_panel.py`, `editor/event_inspector.py` e `editor/tileset_palette.py` (Camada UI `PySide6`)
- **Sincronização única de `map_data` e Geometria/Scroll:**
  - Atualizar `create_empty_map()` para gerar todos os campos exigidos pelo `schemas/map.schema.json` (mantendo o parâmetro opcional `layer_count` compatível com testes unitários/UI existentes).
  - Criar `MapCanvas.set_map_data(new_map_data, record_history=False)` que atualiza `self.map_data` **in-place** (`clear()` + `update()`), registra snapshot opcional no `UndoRedoStack`, recarrega `tile_size`, `tileset_cache` e `events`, limpa estados transitórios de arraste/preview, recalcula `sizeHint()`/`setMinimumSize()`/`resize()`/`updateGeometry()` e emite `map_changed` + `emit_viewport_changed()`.
  - Corrigir `MapCanvas.get_viewport_rect()` para ler o tamanho real da viewport e a posição das barras de rolagem do `QScrollArea` pai (combinados com `pan_offset`), conectando `horizontalScrollBar().valueChanged`, `verticalScrollBar().valueChanged` e `resizeEvent` ao `MinimapWidget`.
  - Adicionar `LayerPanel.sync_from_map_data()` e gravar alterações de `visivel`, `opacidade` e `travada` diretamente em `canvas.map_data["camadas"]`, refletindo visibilidade também no `MinimapWidget`.
- **Ferramentas, Autotile, Colisão e Seleção/Cópia/Colagem:**
  - Interpolar células entre eventos `mouseMoveEvent` consecutivos via `bresenham_line`; aplicar `apply_autotile_brush` durante todo o arraste do pincel quando `autotile_enabled=True`, coalescendo `CellChange`s do traço para `undo`/`redo` único.
  - Usar coordenada limitada às bordas do mapa (`_clamped_cell_from_pos`) durante arrastes ativos de retângulo, círculo, `Shift` + borracha, retângulo de colisão e seleção, evitando cancelamento ao soltar o mouse fora da borda, e desenhar o contorno/preenchimento exato das células no `paintEvent`.
  - Registrar `CollisionChange` no `UndoRedoStack` para lápis, borracha, `Shift` + borracha retangular e retângulo no modo **Editar Colisão**; sincronizar `checked` entre `event_mode_action` e `collision_mode_action`.
  - Adicionar ferramenta `"select"` (**Seleção**) + ações/atalhos `Ctrl+C` (**Copiar Região**) e `Ctrl+V` (**Colar Região**) integrados a `copy_region_to_clipboard` e `paste_clipboard_at`.
  - Adicionar ação/método `load_tileset_file()` em `EditorMainWindow` sincronizando `map_data["tileset_id"]`, `TilesetPalette` e `MapCanvas`, e garantir que `TilesetPalette.load_tileset()` emita `tile_selected` caso o índice selecionado seja reajustado.
- **Inspetor de Eventos e Atalhos de Teclado:**
  - Desabilitar `EventInspector` na janela principal enquanto nenhum evento estiver selecionado (`selected_event_cell is None`), habilitando-o ao selecionar/criar evento no canvas; limitar `pos_x_spin`/`pos_y_spin` às dimensões atuais do mapa, usar `editingFinished` em vez de `valueChanged` nos spinboxes de posição, impedir sobrescrita acidental de célula já ocupada por outro evento em `MapCanvas.update_event`, e adicionar `flush_pending_edits()` antes de salvar/executar **Teste Rápido**.
  - Tratar atalhos `G`, `B`, `E`, `F`, `Ctrl+Z`, `Ctrl+Y`, `Ctrl+C`, `Ctrl+V` e modificador `Espaço` (pan) de forma segura: ignorar teclas simples quando o foco estiver em campos de edição (`QLineEdit`/`QAbstractSpinBox`), funcionar tanto via `QShortcut` quanto via `keyPressEvent` (`pytest-qt` headless) sem disparo duplo, e limpar `_space_held` em `focusOutEvent`.
  - Criar `editor/__main__.py` para abertura direta via `python -m editor`.

## Arquivos a Criar / Alterar
- `core/map_data.py` (alterar)
- `core/drawing_tools.py` (alterar)
- `runtime/__main__.py` (criar)
- `runtime/tileset.py` (alterar)
- `editor/__main__.py` (criar)
- `editor/main_window.py` (alterar)
- `editor/map_canvas.py` (alterar)
- `editor/minimap.py` (alterar)
- `editor/layer_panel.py` (alterar)
- `editor/event_inspector.py` (alterar)
- `editor/tileset_palette.py` (alterar)
- `specs/capacidades/core_dados/spec.md`, `specs/capacidades/editor_interface/spec.md`, `specs/capacidades/ferramentas_desenho/spec.md`, `specs/capacidades/runtime_navegacao/spec.md` (atualizar esclarecimentos)
- `tests/unit/test_map_resize.py`, `tests/unit/test_drawing_tools.py` (reforçar)
- `tests/integration/test_runtime_QuickTest` / `tests/integration/test_runtime_navigation.py` e `tests/integration/test_runtime_tileset.py` (reforçar)
- `tests/ui/test_resize_map_ui.py`, `tests/ui/test_editor_qol.py`, `tests/ui/test_quick_test_ui.py`, `tests/ui/test_tileset_palette_ui.py`, `tests/ui/test_collision_mode_ui.py`, `tests/ui/test_events_and_variables_ui.py`, `tests/ui/test_editor_interface.py`, `tests/ui/test_eraser_drag_ui.py` (fortalecer com interações reais)

## Contratos e Schemas
- Nenhum arquivo em `schemas/` precisa ser quebrado ou alterado; `create_empty_map()` passa a cumprir integralmente `schemas/map.schema.json`.
- Fronteiras de `docs/ARCHITECTURE.md` rigorosamente preservadas e verificadas via `scripts/check_architecture.py`:
  - `core/` -> apenas biblioteca padrão + `jsonschema`.
  - `runtime/` -> apenas biblioteca padrão + `core/` + `pygame`.
  - `editor/` -> apenas biblioteca padrão + `core/` + `PySide6` (acionando `runtime` exclusivamente via `subprocess.Popen`).

## Riscos e Regressão
- **Preservação de testes existentes:** Nenhum `assert` existente será removido ou enfraquecido (Regra 4 de `AGENTS.md`). Assinaturas públicas (`create_empty_map`, `launch_quick_test`, `resize_map`, `UndoRedoStack`) mantêm compatibilidade total com chamadas existentes.
- **Persistência UTF-8:** Todas as leituras e gravações JSON em `core/`, `editor/` e `runtime/__main__.py` utilizam `pathlib.Path` com `encoding="utf-8"`.
