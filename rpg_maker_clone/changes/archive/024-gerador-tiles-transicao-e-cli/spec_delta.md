# Spec Delta: 024-gerador-tiles-transicao-e-cli

## MODIFIED Requirements (em `specs/capacidades/core_dados/spec.md`)

### Requirement: Reorganização dos assets padrão 32x32 RGBA gerados
O script gerador `scripts/generate_default_tileset.py` MUST gerar:
- `assets/tilesets/autotile_padrao.png` em **32×32** PNG RGBA contendo autotiles de **pisos/terrenos** (grama, água, areia, terra, pedra/estrada, etc.) com **transição suave estilo RPG Maker nas bordas** (sem bordas externas totalmente transparentes), **paredes**, **telhados**, **cercas**, **trilhos de trem** e **variações de cenário/vegetação** (árvores, arbustos, flores), preservando transparência RGBA real (`alpha == 0`) apenas nos elementos estruturais de sobreposição (ex.: copas de árvores, cercas, trilhos, telhados, arbustos e flores).
- `assets/tilesets/tileset_padrao.png` em **32×32** PNG RGBA com transparência real contendo objetos únicos/pontuais (portas, baús, janelas, móveis, chaminés, placas e decorações pontuais).
- Suporte a CLI via `argparse` (`--tiles`, `--autotiles`, `--seed`, `--output-dir`) com geração procedural de alta variedade visual para volumes pequenos (ex.: `10`, `15`) até grandes (ex.: `400`).

#### Scenario: Autotiles de terreno base possuem transição estilo RPG Maker sem borda totalmente transparente
- **WHEN** `generate_default_autotile()` é executado
- **THEN** as variantes dos autotiles de terreno base (ex.: grama, água, areia, terra, estrada) não possuem pixels com `alpha == 0` nas bordas externas e exibem transição/borda complementar suave

#### Scenario: Elementos de sobreposição e tiles fixos preservam transparência RGBA real
- **WHEN** `generate_default_autotile()` e `generate_default_tileset()` são executados
- **THEN** os tiles fixos de objetos únicos e os autotiles de sobreposição (árvores, cercas, trilhos, arbustos, flores) possuem pixels transparentes (`alpha == 0`) nas áreas de fundo

#### Scenario: Folha de autotile padrão contém categorias estruturais essenciais
- **WHEN** `generate_default_autotile()` é executado com configuração padrão
- **THEN** a folha resultante possui ao menos 12 blocos verticais de terreno cobrindo pisos, paredes, telhados, cercas, trilhos de trem e vegetação

#### Scenario: Execução via CLI com diferentes quantidades de tiles e autotiles
- **WHEN** `scripts/generate_default_tileset.py` é executado via CLI com `--tiles N --autotiles M --output-dir <dir> --seed <seed>` (ex.: `10`, `15`, `64`/`100`)
- **THEN** ambos os PNGs são gerados no diretório indicado com dimensões válidas em múltiplos de `32×32`, formato PNG RGBA (color type 6) e exatamente a quantidade de blocos/tiles solicitada (arredondada à grade de colunas para `tileset_padrao.png` quando necessário)

#### Scenario: Alta variedade visual sem repetição de blocos em volumes maiores
- **WHEN** o gerador cria um volume maior (ex.: `64` ou `100` tiles fixos e/ou autotiles)
- **THEN** os blocos de autotile e os tiles fixos apresentam hashes de pixels distintos entre si, sem blocos idênticos repetidos
