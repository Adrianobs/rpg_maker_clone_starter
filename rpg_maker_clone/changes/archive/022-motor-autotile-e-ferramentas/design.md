# Design: 022-motor-autotile-e-ferramentas

## Arquivos a Criar / Alterar
- `core/autotile.py`: evoluir o cálculo de bitmask para 8-vizinhos (ortogonais + diagonais/cantos internos), definir tabela de mapeamento de variantes e adicionar helpers puros de recálculo em lote (para formas geométricas e para borracha).
- `editor/canvas.py` (ou módulo equivalente de canvas do editor):
  - Integrar recálculo automático de vizinhos 8-vizinhos de autotile na borracha (clique simples, arraste contínuo e `Shift` + arraste retangular), preservando o `old_value` original de cada célula alterada para agrupamento único no `UndoRedoStack`.
  - Integrar aplicação em lote de autotile nas ferramentas `rectangle`, `circle`, `triangle` e `polygon` (rasterizar todas as células da forma primeiro, depois recalcular bitmasks de todas as células da forma + vizinhos 8-vizinhos afetados em uma única operação no `UndoRedoStack`).
  - Garantir fallback seguro de recorte caso a folha PNG carregada possua apenas 16 variantes legadas.
- `runtime/renderer.py` (ou módulo equivalente de renderização de tiles do runtime, se usar cálculo de recorte próprio): garantir que o mapeamento de `tile_id >= AUTOTILE_ID_BASE` para `(col, row)` reutilize exatamente o helper de `core/autotile.py` com fallback seguro para folhas legadas de 16 variantes.
- `scripts/generate_default_tileset.py`: atualizar a geração da folha `assets/tilesets/autotile_padrao.png` (32×32 RGBA) para desenhar as variantes de cantos internos/diagonais no layout vertical de 4 colunas por bloco de terreno.
- `assets/tilesets/autotile_padrao.png`: asset regenerado via `scripts/generate_default_tileset.py`.
- `tests/unit/test_autotile.py`: testes unitários para bitmask 8-vizinhos/cantos internos, isolamento entre terrenos, borracha recalculando vizinhos e formas geométricas em lote + `UndoRedoStack`.
- `tests/ui/test_autotile_tools_ui.py`: testes reais de UI com `pytest-qt` instanciando `EditorMainWindow()` para validar borracha (clique, arraste contínuo e `Shift` + retângulo) e ferramentas geométricas (`rectangle`, `circle`, `triangle`, `polygon`) com autotile, undo/redo e sincronização de `canvas`, `minimap`, `layer_panel` e `event_inspector`.

## Arquitetura Técnica

### 1. Cálculo de Bitmask 8-Vizinhos (Ortogonais + Diagonais / Cantos Internos)
Em `core/autotile.py` (lógica pura, sem imports de PySide6/pygame):
- **Bits ortogonais (4 bits):**
  - `N = 1` `(x, y - 1)`
  - `E = 2` `(x + 1, y)`
  - `S = 4` `(x, y + 1)`
  - `W = 8` `(x - 1, y)`
- **Bits diagonais condicionados (4 bits):**
  Um vizinho diagonal só contribui para a máscara quando **os dois vizinhos ortogonais adjacentes também pertencem ao mesmo `terrain_index`** (regra padrão de blob autotile 47 variantes):
  - `NE = 16` se `N` e `E` presentes e `(x + 1, y - 1)` pertence ao mesmo `terrain_index`
  - `SE = 32` se `S` e `E` presentes e `(x + 1, y + 1)` pertence ao mesmo `terrain_index`
  - `SW = 64` se `S` e `W` presentes e `(x - 1, y + 1)` pertence ao mesmo `terrain_index`
  - `NW = 128` se `N` e `W` presentes e `(x - 1, y - 1)` pertence ao mesmo `terrain_index`
- **Tabela canônica de 47 variantes (`MASK_TO_VARIANT`):**
  - As 47 combinações válidas de `mask_8way` (onde cada bit diagonal só pode ser `1` se seus dois ortogonais forem `1`) são mapeadas deterministicamente para índices de variante `0..46` (em um bloco de `4` colunas × `12` linhas = `48` células por terreno, mantendo largura fixa de 4 colunas e empilhamento vertical infinito).
  - **Compatibilidade retroativa com folhas legadas (16 variantes):**
    - As primeiras 16 variantes (`0..15`) podem corresponder diretamente às combinações cardinais (ou `variant_to_legacy_cardinal_mask(mask_8way) -> mask_8way & 0x0F`).
    - Ao recortar a folha PNG no `editor/` e no `runtime/`, se a imagem carregada tiver altura compatível apenas com o layout legado (4 linhas por terreno / 16 variantes), o resolvedor de recorte faz fallback automático para a máscara cardinal (`mask_8way & 0x0F`), evitando índices fora da imagem ou tiles em branco.
  - **Endereçamento:**
    - `tile_id = AUTOTILE_ID_BASE + terrain_index * AUTOTILE_STRIDE + variant_index` (com `AUTOTILE_STRIDE = 48`, mantendo `terrain_index = (tile_id - AUTOTILE_ID_BASE) // AUTOTILE_STRIDE` e `variant_index = (tile_id - AUTOTILE_ID_BASE) % AUTOTILE_STRIDE`).
    - O recorte na folha infinita vertical permanece `col = variant_index % 4` e `row = terrain_index * (AUTOTILE_STRIDE // 4) + (variant_index // 4)`.
    - Isolamento estrito mantido: células fora dos limites do mapa, vazias (`-1`), de tiles comuns (`< AUTOTILE_ID_BASE`) ou de outro `terrain_index` nunca ativam bits de conexão.

### 2. Recálculo Automático na Borracha
- Criar helper puro em `core/autotile.py` (ex.: `erase_tiles_with_autotile_recalc(grid, cells)`):
  1. Para cada célula `(x, y)` válida em `cells`, define `grid[y][x] = -1`.
  2. Coleta o conjunto de vizinhos afetados em 8 direções (`dx in (-1, 0, 1), dy in (-1, 0, 1)`) de todas as células apagadas que estejam dentro dos limites do mapa e que contenham um tile de autotile (`tile_id >= AUTOTILE_ID_BASE`).
  3. Recalcula o `tile_id` de cada vizinho afetado preservando o `terrain_index` daquele vizinho (mesmo que a borracha tenha apagado tiles de terrenos diferentes ou adjacentes a múltiplos terrenos).
  4. Retorna o dicionário/lista de mudanças `{(x, y): (old_val, new_val)}` contendo apenas células cujo valor efetivamente mudou.
- No `editor/` (canvas):
  - **Clique simples:** chama o helper para `[(cx, cy)]` e registra uma única operação no `UndoRedoStack`.
  - **Arraste contínuo:** mantém um dicionário `stroke_originals: dict[tuple[int, int], int]` durante o traço. A cada nova célula alcançada (incluindo interpolação de linha), registra o valor original antes da primeira modificação tanto da célula apagada quanto de qualquer vizinho recalculado, aplica o recálculo imediatamente para feedback visual e, ao soltar o botão do mouse, envia todas as células modificadas em uma única operação no `UndoRedoStack`.
  - **`Shift` + arraste retangular:** durante o arraste exibe apenas o preview retangular; ao soltar o mouse, passa todas as células do retângulo de uma só vez para o helper de remoção em lote e registra uma única operação no `UndoRedoStack`.

### 3. Recálculo em Lote nas Ferramentas Geométricas
- Criar helper puro em `core/autotile.py` (ex.: `apply_autotile_batch(grid, cells, terrain_index)`):
  1. Salva o valor original de cada célula em `cells` e de seus vizinhos 8-vizinhos dentro dos limites do mapa.
  2. **Passo 1 (Rasterização completa):** preenche todas as células válidas de `cells` com o `tile_id` base do `terrain_index` selecionado (garantindo que toda a forma já exista na matriz antes de calcular qualquer bitmask).
  3. **Passo 2 (Recálculo em lote):** constrói o conjunto `affected = cells ∪ {vizinhos 8-vizinhos de cells pertencentes ao mesmo terrain_index}` e recalcula o bitmask 8-vizinhos de cada célula em `affected`.
  4. Retorna apenas as células que mudaram `(x, y, old_val, new_val)` para registro em uma única operação no `UndoRedoStack`.
- No `editor/` (canvas):
  - Nas ferramentas `rectangle`, `circle`, `triangle` e `polygon`:
    - Quando `autotile_enabled` for `True` e `selected_tile_id >= AUTOTILE_ID_BASE`, obter a lista completa de células da forma via `core/drawing_tools.py` e aplicar `apply_autotile_batch(...)` em uma única operação de histórico.
    - Quando `autotile_enabled` for `False` ou `selected_tile_id < AUTOTILE_ID_BASE`, manter exatamente o comportamento atual de pintura de tile comum.

## Contratos e Schemas
- **Schemas:** `schemas/map.schema.json` não requer alteração estrutural; os valores de `camadas[*].dados` continuam inteiros `>= -1`.
- **Fronteiras de camada:**
  - `core/autotile.py` permanece 100% puro (apenas biblioteca padrão do Python).
  - `editor/` e `runtime/` consomem as funções de `core/autotile.py` sem duplicar regras de bitmask.

## Riscos e Regressão
- **Compatibilidade com mapas/testes existentes:** testes unitários antigos que validam `AUTOTILE_ID_BASE`, isolamento por terreno ou máscaras cardinais devem continuar passando ou ser atualizados apenas onde o contrato de variantes 8-vizinhos foi explicitamente evoluído pela spec.
- **Desempenho em formas grandes:** usar `set` para dedup de células afetadas no recálculo em lote evita recalcular a mesma célula múltiplas vezes (complexidade linear `O(|cells|)`).
- **Sincronização de UI:** garantir que após operações de borracha ou forma em lote o `minimap` seja atualizado e `canvas`, `minimap`, `layer_panel` e `event_inspector` permaneçam sincronizados na mesma referência de `map_data`.
