# Design: 018-padrao-64x64-autotile-infinito-e-assets

## 1. Padronização para 64×64
- `schemas/project.schema.json` e `schemas/map.schema.json` mantêm `enum: [16, 32, 48, 64]` para compatibilidade retroativa, garantindo que mapas legados continuem válidos.
- Constante global de padrão (`DEFAULT_TILE_SIZE = 64`) em `core/map_data.py` (e `core/project_data.py` se aplicável), usada por:
  - Criação de novos projetos e mapas (`tamanho_tile_padrao = 64`, `tamanho_tile = 64`).
  - Canvas do editor, paleta de tileset, paleta de autotile e minimapa.
  - Renderização e fatiamento no `runtime/`.
  - Script gerador de assets (`scripts/`).

## 2. Layout da Folha de Autotile Infinita na Vertical
Os autotiles passam a residir em um arquivo PNG RGBA separado do tileset comum, referenciado por `autotile_path` (e `autotile_id`) no mapa.

### Geometria da folha
- **Largura horizontal fixa:** `AUTOTILE_COLS` colunas × `64` px (ex.: `4` colunas = `256` px de largura, representando as 16 variantes do bitmask cardinal em uma grade `4 × 4` por terreno, **ou** `8` colunas = `512` px com 2 terrenos lado a lado ou 4×4 + extras).
- **Layout recomendado por bloco de terreno (4 colunas × 4 linhas = 16 variantes):**
  - Largura fixa da folha: `4 × 64 = 256` px (4 tiles por linha).
  - Altura de cada bloco de terreno: `4 × 64 = 256` px (4 linhas = 16 variantes de bitmask `0..15`).
  - Altura total da folha: `N × 256` px, **dinâmica e ilimitada na vertical**, onde `N >= 1` é a quantidade de terrenos empilhados (ex.: bloco 0 = grama, bloco 1 = água com borda orgânica, bloco 2 = estrada de terra, bloco 3 = parede/telhado).
  - Validação no carregamento: `largura == 4 * tamanho_tile` (ou múltiplo fixo definido) e `altura % (4 * tamanho_tile) == 0` com `altura >= 4 * tamanho_tile`.

### Endereçamento e separação do tileset comum
- Para não colidir com os índices `0, 1, 2, ...` do tileset comum dentro das matrizes `camadas[i]["dados"]`:
  - `tile_id == -1`: célula vazia.
  - `0 <= tile_id < AUTOTILE_ID_BASE`: tile comum da folha `tileset_path` (`col = tile_id % cols`, `row = tile_id // cols`).
  - `tile_id >= AUTOTILE_ID_BASE` (ex.: `AUTOTILE_ID_BASE = 100000`): tile pertencente à folha `autotile_path`:
    - `local_id = tile_id - AUTOTILE_ID_BASE`
    - `terrain_index = local_id // 16` (bloco vertical de 0 até `N - 1`)
    - `mask = local_id % 16` (variante 0..15 dentro daquele terreno)
    - `col = mask % 4`
    - `row = terrain_index * 4 + (mask // 4)`
- Essa convenção preserva `schemas/map.schema.json` (que já aceita qualquer inteiro `>= -1` em `dados`) sem quebrar mapas antigos.

## 3. Cálculo de Bitmask por Terreno
No `core/autotile.py` (ou módulo equivalente em `core/`):
- Definição de bits cardinais para `mask` em `0..15`:
  - `BIT_UP = 1` (vizinho `(x, y - 1)` pertence ao mesmo terreno)
  - `BIT_RIGHT = 2` (vizinho `(x + 1, y)` pertence ao mesmo terreno)
  - `BIT_DOWN = 4` (vizinho `(x, y + 1)` pertence ao mesmo terreno)
  - `BIT_LEFT = 8` (vizinho `(x - 1, y)` pertence ao mesmo terreno)
- Função pura de pertinência ao terreno:
  - `get_terrain_index(tile_id) -> int | None`: retorna `None` para tiles vazios (`-1`) ou tiles comuns (`< AUTOTILE_ID_BASE`); retorna `(tile_id - AUTOTILE_ID_BASE) // 16` para autotiles.
- Ao recalcular uma célula `(x, y)` para um terreno `t`:
  - Um vizinho só ativa o bit correspondente se `get_terrain_index(neighbor_tile_id) == t`.
  - Tiles comuns ou autotiles de outro terreno `t2 != t` são tratados como **diferentes** (bit `0`), impedindo que bordas/conexões sejam puxadas para outros tipos de terreno ao pintar linhas, pincel contínuo ou retângulos.
  - Ao pintar um lote (pincel por arraste, linha ou retângulo), primeiro preenche-se o terreno `t` em todas as células do lote e depois recalcula-se o bitmask das células pintadas e de seus vizinhos diretos que também pertençam ao mesmo terreno `t`.

## 4. Transparência Real (PNG RGBA)
- **Gerador de assets:** Salvar tileset e folha de autotile em modo `RGBA` com fundo `(0, 0, 0, 0)` para células e áreas de sobreposição (árvores, arbustos, montanhas, cercas, telhados, decorações, bordas orgânicas da água).
- **Editor (`PySide6`):** Carregar `QPixmap`/`QImage` preservando canal alfa (ex.: `QImage.Format_ARGB32`) e desenhar com composição padrão (`QPainter.CompositionMode_SourceOver`) sem preencher fundo opaco atrás das camadas superiores.
- **Runtime (`pygame-ce`):** Carregar superfícies com `SRCALPHA` (e `convert_alpha()` quando houver display inicializado, com fallback seguro em `SDL_VIDEODRIVER=dummy`) ao fatiar `tileset_path` e `autotile_path`.

## 5. Arquivos a Tocar na Implementação
- `schemas/project.schema.json` (verificação/default 64 se documentado; manter enum `[16, 32, 48, 64]`)
- `schemas/map.schema.json` (verificação/compatibilidade; manter enum `[16, 32, 48, 64]`)
- `core/map_data.py` (padrão `tamanho_tile = 64`)
- `core/project_data.py` (padrão `tamanho_tile_padrao = 64`)
- `core/autotile.py` (constantes `AUTOTILE_ID_BASE`, `AUTOTILE_COLS = 4`, `AUTOTILE_VARIANTS = 16`, funções de `get_terrain_index`, codificação/decodificação e cálculo de bitmask isolado por terreno)
- `editor/` (paleta de tileset e paleta de autotile com rolagem vertical, renderização RGBA de ambas as folhas no canvas e minimapa, aplicação de autotile por terreno em pincel/arraste/retângulo, diálogo de configuração de mapa)
- `runtime/` (carregamento e fatiamento RGBA de `tileset_path` e `autotile_path` em `64×64` e resolução de `tile_id >= AUTOTILE_ID_BASE`)
- `scripts/` (atualizar script gerador de assets para gerar tileset temático 64×64 RGBA e folha de autotile 64×64 RGBA com 4 terrenos: grama, água, estrada de terra, parede/telhado)
- `assets/tilesets/` (novos/atualizados PNGs 64×64 RGBA)
- `tests/unit/` (testes de `tamanho_tile = 64`, endereçamento vertical infinito de autotile e bitmask isolado por terreno)
- `tests/integration/` (testes headless `SDL_VIDEODRIVER=dummy` renderizando tileset e autotile 64×64 RGBA)
- `tests/ui/` (testes `pytest-qt` verificando paleta de autotile vertical, sincronização canvas/minimap/layer_panel e pintura sem contaminação entre terrenos)
