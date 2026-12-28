# Design Técnico: 017-paleta-colisao-direcional

## Arquitetura e Mapeamento de Dados

### 1. Codificação de Colisão Direcional (`core/`)
Para manter **100% de compatibilidade retroativa** com mapas antigos (`0` = livre, `1` = bloqueio total), cada célula da matriz `colisao` passa a ser um inteiro `0..127` com o seguinte contrato:

| Constante | Valor | Significado |
|---|---|---|
| `COLLISION_FREE` | `0` | Livre / passável nas 4 direções (legado) |
| `COLLISION_BLOCK_ALL` | `1` | Bloqueio total nas 4 direções (legado) |
| `FLAG_DIRECTIONAL` | `0x10` (16) | Indica que os bits `0..3` são máscara de bloqueio direcional |
| `BLOCK_UP` | `0x01` (1) | Bloqueia movimento para **cima** (dentro de `FLAG_DIRECTIONAL`) |
| `BLOCK_DOWN` | `0x02` (2) | Bloqueia movimento para **baixo** (dentro de `FLAG_DIRECTIONAL`) |
| `BLOCK_LEFT` | `0x04` (4) | Bloqueia movimento para a **esquerda** (dentro de `FLAG_DIRECTIONAL`) |
| `BLOCK_RIGHT` | `0x08` (8) | Bloqueia movimento para a **direita** (dentro de `FLAG_DIRECTIONAL`) |
| `LVL_0` | `0x00` (0) | Nível de camada 0 (padrão) |
| `LVL_1` | `0x20` (32) | Nível de camada 1 |
| `LVL_BLK` | `0x40` (64) | Nível de bloqueio explícito (`LVL BLK`) |

Exemplos de decodificação:
- `0` -> livre nas 4 direções, nível `LVL_0`.
- `1` -> bloqueio total (cima, baixo, esquerda, direita), nível `LVL_0`.
- `0x10 | 0x01` (`17`) -> bloqueia apenas **cima**.
- `0x10 | 0x03` (`19`) -> bloqueia **cima** e **baixo**.
- `0x10 | 0x0F` (`31`) -> bloqueia as 4 direções.
- `0x20` (`32`) -> `LVL 1` (livre).
- `0x40` (`64`) -> `LVL BLK` (bloqueio total).

### 2. Arquivos a tocar
- `schemas/map.schema.json`: ampliar `properties.colisao.items.items` de `enum: [0, 1]` para `type: "integer", minimum: 0, maximum: 127`.
- `core/collision.py` *(novo)*: constantes e funções puras (`decode_collision`, `encode_collision`, `is_fully_blocked`, `is_direction_blocked`, `get_collision_level`).
- `core/map_data.py`: garantir que `resize_map` e criação de mapa preservem códigos inteiros da matriz `colisao` (`0` ao expandir).
- `runtime/collision.py`: atualizar checagem de colisão para consultar `core.collision` e bloquear/permitir entrada e saída conforme a direção do movimento e compatibilidade com `0`/`1`.
- `editor/collision_palette.py` *(novo)*: gerar ícones/tiles programaticamente via `QPainter`/`QPixmap` para livre, bloqueio total, todas as combinações de setas/bloqueios direcionais (4 direções) e níveis `LVL 0`, `LVL 1`, `LVL BLK`.
- `editor/tile_palette.py` (ou widget da paleta na barra esquerda): suportar alternância entre o modo **tileset** e o modo **paleta de colisão**, restaurando o tileset ativo ao sair do modo **Editar Colisão**.
- `editor/map_canvas.py`:
  - Usar o valor de colisão selecionado na paleta ao pintar no modo **Editar Colisão** (com `lápis`, `borracha` -> `0`, `Shift + borracha` -> `0`, `retângulo`).
  - Renderizar no overlay de colisão as setas/ícones direcionais e indicadores de nível sobre cada célula não nula.
- `editor/main_window.py`: conectar o toggle **Editar Colisão** para alternar a paleta esquerda e sincronizar o valor selecionado com o `MapCanvas`.
- `tests/unit/test_directional_collision.py` *(novo)*: validar schema, helpers de bitmask, `resize_map` e compatibilidade retroativa com `0`/`1`.
- `tests/integration/test_directional_collision_runtime.py` *(novo)*: validar movimento headless em `runtime/` bloqueando direções proibidas e liberando permitidas.
- `tests/ui/test_collision_palette_ui.py` *(novo)*: validar via `pytest-qt` em `EditorMainWindow()` a troca de paleta ao entrar/sair de **Editar Colisão**, seleção e pintura de tile direcional no canvas.

## Fronteiras Arquiteturais
- `core/collision.py` importa apenas biblioteca padrão do Python (sem PySide6 nem pygame).
- `runtime/collision.py` importa `core/collision.py` e `pygame`.
- `editor/collision_palette.py` gera gráficos apenas com `PySide6.QtGui` (`QPainter`, `QPixmap`, `QColor`, `QPen`), sem arquivos PNG externos.
