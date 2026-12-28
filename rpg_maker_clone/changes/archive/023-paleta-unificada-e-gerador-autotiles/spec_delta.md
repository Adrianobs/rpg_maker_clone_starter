# Spec Delta: 023-paleta-unificada-e-gerador-autotiles

## Capacidade: `editor_interface`

### MODIFIED Requirements

#### Requirement: Paleta de tileset vertical baseada em PNG com rolagem
O sistema MUST exibir na barra lateral esquerda uma **paleta unificada** contínua combinando autotiles e tiles fixos em uma única grade responsiva com rolagem exclusivamente vertical (`ScrollBarAlwaysOff` na horizontal, nunca expandindo horizontalmente), calculando dinamicamente quantas colunas de tiles cabem na largura atual da barra lateral esquerda (ao abrir e ao redimensionar o `QSplitter` ou a janela). A paleta MUST exibir primeiro **1 ícone representante por terreno de autotile** (sem listar os 16/47 blocos internos repetidos do bitmask), emitindo `tile_id >= AUTOTILE_ID_BASE` ao clicar, e logo abaixo os **tiles fixos** (`0..N`) emitindo o ID comum ao clicar.

##### Scenario: Paleta unificada exibe 1 representante por terreno seguido dos tiles fixos
- **WHEN** o usuário abre o `EditorMainWindow` com `autotile_padrao.png` e `tileset_padrao.png` carregados
- **THEN** a paleta unificada exibe exatamente 1 ícone por terreno de autotile no topo (sem repetir as 16/47 variantes do bitmask) e logo abaixo exibe os tiles fixos da folha de tileset, mantendo `horizontalScrollBarPolicy == ScrollBarAlwaysOff`

##### Scenario: Clique em representante de autotile emite tile_id >= AUTOTILE_ID_BASE
- **WHEN** o usuário clica em um ícone representante de terreno de autotile na paleta unificada
- **THEN** o sinal de seleção emite um `tile_id >= AUTOTILE_ID_BASE` correspondente àquele terreno (`get_terrain_index(tile_id) == terrain_index`)

##### Scenario: Clique em tile fixo emite ID comum
- **WHEN** o usuário clica em um tile fixo na seção inferior da paleta unificada
- **THEN** o sinal de seleção emite o `tile_id` comum (`0 <= tile_id < AUTOTILE_ID_BASE`)

##### Scenario: Paleta responsiva sem rolagem horizontal ao redimensionar
- **WHEN** o usuário redimensiona a largura da barra lateral esquerda via `QSplitter` ou redimensionamento da janela
- **THEN** a paleta unificada mantém a barra de rolagem horizontal desabilitada (`ScrollBarAlwaysOff`), recalcula dinamicamente o número de colunas conforme a largura disponível e quebra os tiles para baixo preservando a seleção correta de `tile_id`

### MODIFIED Requirements

#### Requirement: Modo opcional de autotile ao pintar
O sistema MUST permitir selecionar terrenos de autotile diretamente na seção superior da **paleta unificada** (sem exigir uma paleta separada), operando em **32×32** com transparência RGBA. Ao clicar em um representante de terreno (`tile_id >= AUTOTILE_ID_BASE`), a lógica de bitmask 8-vizinhos isolado por terreno continua sendo aplicada em cliques, arrastes, ferramentas geométricas em lote e borracha com recálculo de vizinhos. Quando um tile fixo (`0 <= tile_id < AUTOTILE_ID_BASE`) estiver selecionado, o canvas MUST pintar o tile comum diretamente sem cair na faixa legada `TERRAIN_BASE_TILE_IDS`.

## Capacidade: `core_dados`

### ADDED Requirements

#### Requirement: Reorganização dos assets padrão 32x32 RGBA gerados
O script gerador `scripts/generate_default_tileset.py` MUST gerar:
- `assets/tilesets/autotile_padrao.png` em **32×32** PNG RGBA com transparência real contendo os terrenos e vegetações conectáveis (grama, água, areia, terra, estradas, paredes, telhados, árvores, arbustos, flores), totalizando ao menos 10 blocos verticais de terreno.
- `assets/tilesets/tileset_padrao.png` em **32×32** PNG RGBA com transparência real contendo apenas objetos únicos/pontuais (portas, baús, janelas, móveis, chaminés, placas e decorações pontuais).

##### Scenario: Folha de autotile gerada possui dimensões, modo RGBA e contagem de terrenos corretos
- **WHEN** `generate_default_autotile()` é executado
- **THEN** o PNG resultante possui largura igual a `AUTOTILE_COLS * 32`, altura múltipla de `AUTOTILE_BLOCK_ROWS * 32`, formato RGBA (color type 6) com transparência real e pelo menos 10 terrenos verticais

##### Scenario: Tileset fixo gerado possui dimensões 32x32 e modo RGBA com transparência real
- **WHEN** `generate_default_tileset()` é executado
- **THEN** o PNG resultante possui largura e altura múltiplas de `32`, formato RGBA (color type 6) e pixels transparentes (`alpha == 0`) no fundo dos objetos únicos
