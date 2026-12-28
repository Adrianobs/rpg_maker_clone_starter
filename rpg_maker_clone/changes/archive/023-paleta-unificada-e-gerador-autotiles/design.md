# Design: 023-paleta-unificada-e-gerador-autotiles

## Arquitetura da Paleta Unificada
Em vez de exibir `AutotilePalette` e `TilesetPalette` em seções/grades separadas, a paleta de tiles na barra lateral esquerda passa a renderizar uma **única grade contínua com rolagem exclusivamente vertical** (`ScrollBarAlwaysOff` na horizontal, mantendo o wrap responsivo da mudança 021):

```
┌──────────────────────────────────┐
│ [L0][L1][L2][L3][L4][EV][COL]    │  <- Barra de 7 ícones (021)
├──────────────────────────────────┤
│ [AT0][AT1][AT2][AT3][AT4][AT5]   │  <- 1 ícone representante por terreno
│ [AT6][AT7][AT8][AT9]             │     (tile_id >= AUTOTILE_ID_BASE)
│ ───────────────────────────────  │  <- Separador visual discreto (opcional)
│ [T0 ][T1 ][T2 ][T3 ][T4 ][T5 ]   │  <- Tiles fixos (0..N)
│ [T6 ][T7 ][T8 ]...               │     (tileset_padrao.png)
└──────────────────────────────────┘
```

### Regras de Renderização e Seleção
1. **Cálculo dinâmico de colunas:** `cols = max(1, viewport_width // tile_size)` — recalculado em `resizeEvent` e `showEvent`, mantendo `horizontalScrollBarPolicy == ScrollBarAlwaysOff`.
2. **Ícones representantes de autotile (topo):**
   - Para cada `terrain_index` em `0..autotile_cache.terrain_count - 1`, exibir exatamente **1 slot** usando a variante representante (ex.: `mask = 0` ou máscara de ícone/bloco isolado, via `make_autotile_id(terrain_index, 0)` / `get_autotile_cell_coords(terrain_index, mask, legacy_16=...)`).
   - Clicar nesse slot emite `tile_selected(make_autotile_id(terrain_index, 0))`, garantindo `tile_id >= AUTOTILE_ID_BASE`.
   - Os 16/47 blocos internos do bitmask **não** são listados na paleta.
3. **Tiles fixos (abaixo):**
   - Logo após a última linha de autotiles (com quebra de linha limpa ou separador horizontal entre as seções), exibir os tiles fixos `0..tileset_tile_count - 1` recortados de `QtTilesetCache`.
   - Clicar em um slot de tile fixo emite `tile_selected(tile_id)` com `0 <= tile_id < AUTOTILE_ID_BASE`.
4. **Modo Editar Colisão:**
   - Continua substituindo a paleta unificada por `CollisionPalette` e restaurando a paleta unificada ao sair do modo, preservando `tileset_path` e `autotile_path` do mapa ativo.
5. **Compatibilidade de estado:**
   - `selected_tile_id` continua sendo um único inteiro compartilhado entre paleta e `MapCanvas`, mantendo `canvas`, `minimap`, `layer_panel` e `event_inspector` sincronizados.

## Nova Organização dos Assets (`scripts/generate_default_tileset.py`)
Todos os assets continuam em **32×32 px**, formato **PNG RGBA** com transparência real (`alpha = 0` no fundo de elementos de sobreposição e bordas orgânicas).

### 1. Folha de Autotile (`assets/tilesets/autotile_padrao.png`)
Largura fixa: `AUTOTILE_COLS * 32 = 128 px` (4 colunas).
Altura dinâmica: `TERRAIN_COUNT * AUTOTILE_BLOCK_ROWS * 32` (`12` linhas por terreno no formato 47 variantes).
Terrenos gerados (10 blocos verticais = `128 × 3840 px`):
1. `0` — Grama
2. `1` — Água (com borda orgânica e transparência)
3. `2` — Areia
4. `3` — Terra
5. `4` — Estrada
6. `5` — Parede
7. `6` — Telhado
8. `7` — Árvore (com canal alfa transparente)
9. `8` — Arbusto (com canal alfa transparente)
10. `9` — Flores (com canal alfa transparente)

### 2. Tileset Fixo (`assets/tilesets/tileset_padrao.png`)
Apenas objetos únicos/pontuais (32×32, PNG RGBA com fundo transparente), em largura fixa de 8 colunas (`256 px`):
- Linha 0: portas, baús, janelas, chaminés
- Linha 1: móveis (mesa, cadeira, cama, estante, barril, caixote, baú aberto, vaso)
- Linha 2: placas, lampião, poço, fogueira, monumento e decorações pontuais

(A altura total ajusta-se ao número de linhas de objetos únicos, múltipla de `32 px`.)

## Arquivos Exatos a Tocar na Implementação
- `scripts/generate_default_tileset.py` — reorganizar funções de desenho entre `autotile_padrao.png` (10 terrenos) e `tileset_padrao.png` (apenas objetos únicos), ambos em 32×32 RGBA.
- `assets/tilesets/autotile_padrao.png` — regenerado pelo script.
- `assets/tilesets/tileset_padrao.png` — regenerado pelo script.
- `editor/tileset_palette.py` — evoluir a paleta para exibir 1 representante por terreno de autotile no topo e tiles fixos logo abaixo em uma única grade/rolagem vertical responsiva.
- `editor/main_window.py` — integrar a paleta unificada na barra lateral esquerda (substituindo a exibição separada de `AutotilePalette` e `TilesetPalette` se necessário), mantendo a troca para `CollisionPalette` e a barra de 7 ícones.
- `tests/unit/test_tileset_generator.py` (novo) ou `tests/unit/test_tileset.py` — validar dimensões, modo RGBA com transparência real e contagem de terrenos nos PNGs gerados.
- `tests/ui/test_unified_palette_ui.py` (novo) — testar via `pytest-qt` em `EditorMainWindow()` que a paleta exibe 1 representante por terreno seguido dos tiles fixos, sem scrollbar horizontal, e emite `tile_id >= AUTOTILE_ID_BASE` para autotiles e ID comum para tiles fixos.
- **Não tocar em `runtime/`** (a renderização já consome `AUTOTILE_ID_BASE` e `tileset_padrao.png`/`autotile_padrao.png` via `core/autotile.py` e `core/tileset.py`).
- **Opcional em `core/`:** apenas se alguma constante de contagem de terrenos padrão precisar ser exposta; caso contrário, `core/autotile.py` permanece inalterado.
