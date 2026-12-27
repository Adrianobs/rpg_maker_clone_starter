# Design: Tileset Visual em PNG estilo RPG Maker XP (`008-tileset-imagem-png`)

## Visão Geral da Arquitetura
A mudança mantém as fronteiras de importação definidas em `docs/ARCHITECTURE.md`:
- `core/` recebe apenas lógica pura de matemática/validação de grade do tileset (sem `PySide6` nem `pygame`).
- `editor/` carrega a imagem PNG com `QPixmap` / `QImage` do `PySide6`, exibindo os recortes na paleta (com `QScrollArea` vertical) e no canvas.
- `runtime/` carrega a imagem PNG com `pygame.image.load`, fatiando em superfícies por `tile_id` para renderização das 5 camadas, com fallback seguro quando `pygame` estiver em modo headless (`SDL_VIDEODRIVER=dummy`) ou quando o arquivo não existir.
- `scripts/generate_default_tileset.py` gera `assets/tilesets/tileset_padrao.png` de forma determinística e sem dependências externas pesadas (usando biblioteca padrão + `zlib`/`struct` para PNG válido ou `pygame` se disponível).

## Modelo de Fatiamento (Tileset Vertical estilo RPG Maker XP)
- **Largura fixa:** múltipla de `tamanho_tile` (ex.: `cols = 8` → `256px` para `tamanho_tile = 32`).
- **Altura dinâmica/infinita:** qualquer inteiro positivo múltiplo de `tamanho_tile` (`rows = image_height // tamanho_tile`).
- **Cálculo de coordenadas do tile:**
  - `col = tile_id % cols`
  - `row = tile_id // cols`
  - `x = col * tamanho_tile`
  - `y = row * tamanho_tile`
  - Retângulo de recorte: `(x, y, tamanho_tile, tamanho_tile)`.
- **Validação de dimensões:**
  - `largura_px > 0`, `altura_px > 0`, `tamanho_tile > 0`.
  - `largura_px % tamanho_tile == 0` e `altura_px % tamanho_tile == 0`.
  - Caso inválido, lançar `ValueError` com mensagem descritiva.
- **Total de tiles:** `cols * rows`.
- **Fallback seguro:** Se o arquivo PNG não existir, não puder ser carregado ou o `tile_id` estiver fora da faixa `[0, total_tiles - 1]`, tanto `editor/` quanto `runtime/` renderizam um bloco de cor sólida / placeholder sem levantar exceção não tratada.

## Arquivos a Criar / Modificar

### Assets e Scripts
- `scripts/generate_default_tileset.py` (novo): gera `assets/tilesets/tileset_padrao.png` (8 colunas × N linhas, `32px` por tile) com tiles reconhecíveis: grama, água, parede, pedra, piso de madeira, árvore, terra/estrada e bloco de sombra/borda.
- `assets/tilesets/tileset_padrao.png` (gerado): imagem PNG inicial produzida pelo script.

### `core/`
- `core/tileset.py` (novo): funções puras para:
  - Validar dimensões do tileset (`largura_px`, `altura_px`, `tamanho_tile`).
  - Calcular quantidade de colunas, linhas e total de tiles.
  - Calcular retângulo de recorte `(x, y, w, h)` a partir de `tile_id`, `cols` e `tamanho_tile`.
  - Resolver caminho do arquivo PNG a partir de `tileset_id` e diretório base (`pathlib.Path`).

### `editor/`
- `editor/tileset_palette.py` (novo ou modificar existente): widget de paleta com rolagem vertical (`QScrollArea`) exibindo os recortes reais do PNG e permitindo selecionar o `tile_id` ativo; fallback seguro quando o PNG não existir.
- `editor/map_canvas.py` (ou arquivo equivalente do canvas no editor): desenhar os tiles reais recortados do PNG nas 5 camadas com suporte a opacidade e fallback seguro quando o arquivo faltar ou `tile_id` for inválido.
- `editor/main_window.py` (ou arquivo equivalente da janela principal): integrar o carregamento do PNG referente ao `tileset_id` do mapa ativo na paleta e no canvas.

### `runtime/`
- `runtime/tileset.py` (novo): carregador/cache de tileset em `pygame-ce` que usa `core/tileset.py` para validar dimensões e calcular recortes, com fallback seguro quando o arquivo não existir ou em modo headless.
- `runtime/renderer.py` (ou arquivo equivalente de renderização no runtime): usar o tileset carregado para desenhar as 5 camadas (`abaixo_jogador` e `acima_jogador`) com tiles reais e fallback seguro.

### `tests/`
- `tests/unit/test_tileset.py` (novo): testes de validação de dimensões múltiplas, cálculo de `col`/`row`/`(x, y, w, h)`, limite de `tile_id` e resolução de caminho.
- `tests/integration/test_runtime_tileset.py` (novo): testes headless (`SDL_VIDEODRIVER=dummy`) de carregamento do PNG gerado, fatiamento por índice e fallback seguro quando o arquivo não existe.
- `tests/ui/test_tileset_palette_ui.py` (novo): testes com `pytest-qt` verificando exibição da paleta com rolagem vertical, seleção de tile e fallback visual sem arquivo PNG.

## Riscos e Mitigações
- **Modo headless no `pygame-ce`:** usar `pygame.image.load(...).convert_alpha()` somente quando houver display inicializado (`pygame.display.get_surface() is not None`), caso contrário manter a `Surface` sem `convert_alpha()` ou com fallback seguro.
- **Compatibilidade com `tileset_id`:** manter `schemas/map.schema.json` compatível sem quebrar mapas existentes; se `tileset_id` não apontar para um PNG existente, aplicar fallback seguro.
- **Performance no `editor/` e `runtime/`:** fazer cache dos recortes (`tile_id -> QPixmap` no editor e `tile_id -> pygame.Surface` no runtime) para evitar re-fatiar a cada quadro.
