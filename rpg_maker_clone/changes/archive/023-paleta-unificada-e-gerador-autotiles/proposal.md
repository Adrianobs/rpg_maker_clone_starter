# Proposal: 023-paleta-unificada-e-gerador-autotiles

## Contexto e Problema
Atualmente, a barra lateral esquerda do editor mantém a paleta de autotiles (`AutotilePalette`) e a paleta de tiles fixos (`TilesetPalette`) como duas áreas separadas e, na folha de autotile, expõe múltiplos blocos/variantes internas do bitmask em vez de apenas um ícone representante por terreno. Além disso, o gerador `scripts/generate_default_tileset.py` mistura terrenos/vegetações conectáveis com objetos únicos no tileset fixo (`tileset_padrao.png`) e gera apenas 4 terrenos em `autotile_padrao.png` (grama, água, estrada de terra, parede/telhado).

## Objetivo
Unificar a seleção de autotiles e tiles comuns em uma **única paleta contínua e responsiva** na barra lateral esquerda (exibindo primeiro 1 ícone representante por terreno de autotile e, logo abaixo, os tiles fixos) e reorganizar `scripts/generate_default_tileset.py` para concentrar terrenos e vegetações conectáveis/variáveis na folha de autotile RGBA 32×32 e deixar apenas objetos únicos/pontuais no tileset fixo RGBA 32×32.

## Escopo
- **Paleta unificada:** Unificar a exibição e seleção de autotiles e tiles comuns em uma única grade/rolagem vertical responsiva (sem scrollbar horizontal, preservando o comportamento da mudança 021).
  - Topo: **1 ícone representante por terreno de autotile** (sem listar os 16/47 blocos internos repetidos do bitmask), emitindo `tile_id >= AUTOTILE_ID_BASE` ao clicar.
  - Abaixo: **tiles fixos** (`0..N`) da folha `tileset_padrao.png`.
- **Gerador Python (`scripts/generate_default_tileset.py`):**
  - `autotile_padrao.png` (32×32, PNG RGBA com transparência real): terrenos e vegetações conectáveis (grama, água, areia, terra, estradas, paredes, telhados, árvores, arbustos, flores).
  - `tileset_padrao.png` (32×32, PNG RGBA com transparência real): apenas objetos únicos/pontuais (portas, baús, janelas, móveis, chaminés, placas e decorações pontuais).
  - Regeneração dos assets em `assets/tilesets/`.
- **Testes:**
  - Unitários em `tests/unit/` validando dimensões, canal alfa RGBA e contagem de terrenos gerados nos PNGs.
  - Testes reais de UI em `tests/ui/` com `pytest-qt` instanciando `EditorMainWindow()`, verificando exibição de 1 representante por terreno de autotile seguido dos tiles fixos, ausência de scrollbar horizontal e emissão correta de `tile_id` ao clicar.

## Não-Objetivos
- Alterar o formato JSON de mapas (`schemas/map.schema.json`) ou o protocolo de endereçamento `AUTOTILE_ID_BASE` / `AUTOTILE_STRIDE` em `core/autotile.py`.
- Alterar o modo de colisão direcional (`CollisionPalette`) ou a barra de 7 ícones de camadas acima da paleta.
- Adicionar novas ferramentas geométricas ou alterar a lógica de bitmask 8-vizinhos concluída na mudança 022.
