# Design Técnico: 020-volta-para-32x32

## Estratégia Geral
A constante `DEFAULT_TILE_SIZE` deve passar de `64` para `32` na camada `core/`, propagando automaticamente para novos mapas, editor, runtime e colisão. O schema `schemas/map.schema.json` já aceita `enum: [16, 32, 48, 64]`, portanto permanece compatível com mapas legados de `64×64` (e `16`/`48`).

O script `scripts/generate_default_tileset.py` deve gerar `tileset_padrao.png` e `autotile_padrao.png` em resolução `32×32` (preservando o canal alfa RGBA).

## Arquivos Exatos a Tocar (para o agente implementador)

### `core/`
- Verificar e atualizar `DEFAULT_TILE_SIZE = 32` e eventuais fallbacks/literais `64` relacionados a tamanho padrão de tile em:
  - `core/map_data.py`
  - `core/tileset.py`
  - `core/collision.py` (apenas se referenciar tamanho de tile padrão)
  - `core/project_data.py` (apenas se referenciar tamanho de tile padrão)

### `editor/`
- Verificar e atualizar referências a `DEFAULT_TILE_SIZE` ou literais `64` usados como tamanho padrão de tile (canvas, paleta de tileset, paleta de autotile, paleta de colisão, minimapa, diálogo de criação/configuração de mapa):
  - `editor/main_window.py`
  - `editor/map_canvas.py`
  - `editor/tileset_palette.py`
  - `editor/minimap.py`
  - `editor/collision_palette.py` (se existir e usar tamanho de tile padrão)

### `runtime/`
- Verificar e atualizar referências a `DEFAULT_TILE_SIZE` ou literais `64` usados como fallback de tamanho de tile/colisão/renderização:
  - `runtime/__main__.py`
  - `runtime/renderer.py`
  - `runtime/collision.py`
  - `runtime/tileset_loader.py` (se existir)

### `schemas/`
- `schemas/map.schema.json`: já possui `"enum": [16, 32, 48, 64]`; confirmar que não há `default: 64` ou restrição incompatível.

### `scripts/` e `assets/`
- `scripts/generate_default_tileset.py`: alterar tile size padrão de `64` para `32`.
- `assets/tilesets/tileset_padrao.png`: regenerar em `32×32` RGBA.
- `assets/tilesets/autotile_padrao.png`: regenerar em `32×32` RGBA.

### `tests/`
- Adaptar asserções e fixtures que assumiam `64×64` como padrão em:
  - `tests/unit/`
  - `tests/integration/`
  - `tests/ui/`
- Garantir que pelo menos um teste de validação continue cobrindo compatibilidade retroativa com `tamanho_tile == 64`.

## Riscos e Cuidados
- Não quebrar testes de UI (`tests/ui/`) que usam coordenadas em pixels no `MapCanvas`; recalcular cliques ou usar `canvas.tile_size` quando aplicável.
- Respeitar as fronteiras arquiteturais (`core/` sem `PySide6`/`pygame`).
- Não enfraquecer asserts existentes sem justificativa da spec.
