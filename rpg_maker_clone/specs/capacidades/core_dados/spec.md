# Especificação Viva: Core de Dados

## Requirements

### Requirement: Persistência de mapa com 5 camadas
O sistema MUST criar, salvar e carregar mapas em UTF-8 com `tamanho_tile = 32` por padrão (mantendo compatibilidade retroativa no schema para `16`, `32`, `48` e `64`), contendo exatamente 5 camadas, adotando em novos mapas o `tileset_id` padrão `"tileset_padrao"`, mantendo `DEFAULT_LAYER_SPECS` consolidado como fonte única de verdade em `core/map_data.py`, centralizando a resolução de caminhos relativos de PNG (`tileset_path`, `autotile_path`, `tileset_id`) em `core/tileset.py` utilizando `pathlib.Path`, e adotando o padrão de profundidade: 2 camadas `abaixo_jogador`, 1 camada `mesma_altura` e 2 camadas `acima_jogador`. O sistema MUST rejeitar arquivos fora do schema com erro explícito.

#### Scenario: Resolução consistente de caminhos relativos de PNG
- **WHEN** um caminho relativo ou absoluto de tileset/autotile PNG é resolvido via `core/tileset.py`
- **THEN** o caminho retornado é um `pathlib.Path` consistente reutilizável igualmente por `editor/` e `runtime/`

#### Scenario: Novo mapa usa tamanho_tile 32 por padrão
- **WHEN** um novo mapa é criado em `core/map_data.py` sem especificar `tamanho_tile`
- **THEN** o mapa retornado possui `tamanho_tile == 32` e é válido em `schemas/map.schema.json`

#### Scenario: Compatibilidade retroativa com mapas legados
- **WHEN** um mapa legado com `tamanho_tile == 64` (ou `16`/`48`) é validado
- **THEN** o mapa continua sendo aceito por `schemas/map.schema.json`

#### Scenario: Profundidade padrão em novos mapas
- **WHEN** um novo mapa é criado em `core/map_data.py`
- **THEN** as camadas 0 e 1 têm `posicao_vertical = "abaixo_jogador"`, a camada 2 tem `"mesma_altura"` e as camadas 3 e 4 têm `"acima_jogador"`

#### Scenario: Compatibilidade retroativa de profundidade
- **WHEN** um mapa existente contendo apenas `"abaixo_jogador"` e `"acima_jogador"` e sem `colisao` é validado
- **THEN** o mapa continua sendo aceito por `schemas/map.schema.json`

#### Scenario: Gravar e recarregar mapa válido
- **WHEN** um mapa de 20 por 15 tiles recebe valores nas camadas 0 e 4 e é salvo em disco
- **THEN** o arquivo recarregado contém exatamente as mesmas dimensões, metadados e matrizes de tiles

#### Scenario: Arquivo com camada faltando
- **WHEN** um JSON contendo apenas 3 camadas é carregado
- **THEN** o sistema levanta exceção de validação sem retornar mapa parcial

### Requirement: Repositório de variáveis tipadas
O sistema MUST permitir criar, ler, atualizar e remover variáveis dos tipos int, float, str, bool e list, sem limite numérico de quantidade. O sistema MUST validar o tipo na atribuição e salvar/carregar em UTF-8 conforme `schemas/variables.schema.json`.

#### Scenario: Salvar e carregar tipos mistos
- **WHEN** o usuário cadastra uma variável int, uma float, uma str com acentos, uma bool e uma list e salva em disco
- **THEN** ao recarregar o arquivo todos os tipos e valores permanecem idênticos

#### Scenario: Tipo incompatível
- **WHEN** uma variável declarada como int recebe uma string
- **THEN** o sistema levanta ValueError ou TypeError explícito

### Requirement: Redimensionamento de mapa com 5 camadas
O sistema MUST fornecer uma função em `core/map_data.py` para redimensionar um mapa existente para novas `largura` e `altura` (inteiros >= 1). O sistema MUST preservar os tiles existentes na região comum `(0..min(largura_antiga, nova_largura)-1, 0..min(altura_antiga, nova_altura)-1)` em todas as 5 camadas, preencher novas células com `-1` ao expandir, recortar excedentes ao reduzir (removendo também eventos cujas coordenadas fiquem fora dos novos limites) e manter o mapa válido perante `schemas/map.schema.json`.

#### Scenario: Expandir mapa preservando tiles existentes
- **WHEN** um mapa de dimensões menores é redimensionado para uma largura e altura maiores
- **THEN** os tiles originais permanecem nas mesmas coordenadas em todas as 5 camadas, as células novas recebem `-1`, `largura` e `altura` são atualizadas e o mapa passa na validação de `schemas/map.schema.json`

#### Scenario: Reduzir mapa recortando camadas
- **WHEN** um mapa é redimensionado para uma largura e altura menores
- **THEN** todas as 5 camadas têm exatamente `nova_altura` linhas e `nova_largura` colunas, os tiles dentro da área preservada permanecem intactos e o mapa passa na validação de `schemas/map.schema.json`

#### Scenario: Dimensões inválidas no redimensionamento
- **WHEN** a função de redimensionamento recebe `largura < 1`, `altura < 1` ou tipo não inteiro
- **THEN** o sistema levanta `ValueError` sem retornar um mapa inválido

### Requirement: Camada dedicada de colisão no mapa
O sistema MUST suportar a propriedade opcional `colisao` no contrato de mapa (`schemas/map.schema.json`) como matriz 2D `altura x largura` de inteiros `0..127` representando colisão direcional por bitmask e níveis de camada/bloqueio (`LVL 0`, `LVL 1`, `LVL BLK`), mantendo compatibilidade retroativa com mapas antigos que utilizem apenas `0` (passável), `1` (bloqueado total) ou não possuam o campo.

#### Scenario: Criação de mapa com matriz de colisão inicial
- **WHEN** um novo mapa é criado em `core/map_data.py`
- **THEN** o mapa contém a matriz `colisao` de dimensões `altura x largura` preenchida com `0` e passa na validação de `schemas/map.schema.json`

#### Scenario: Compatibilidade retroativa com valores 0 e 1
- **WHEN** um mapa legado contendo apenas `0` e `1` em `colisao` é validado e decodificado por `core/collision.py`
- **THEN** o mapa é aceito por `schemas/map.schema.json`, `0` é interpretado como livre nas 4 direções e `1` como bloqueio total

#### Scenario: Persistência e redimensionamento com códigos direcionais
- **WHEN** um mapa contendo códigos direcionais (`16..31`) e níveis (`LVL 1`, `LVL BLK`) em `colisao` é redimensionado via `resize_map`
- **THEN** as células na região comum preservam seus códigos exatos, novas células recebem `0` ao expandir, excedentes são recortados ao reduzir e o mapa permanece válido no schema

### Requirement: Codificação e decodificação de colisão direcional
O sistema MUST fornecer em `core/collision.py` constantes e funções puras para codificar, decodificar, consultar bloqueios direcionais (`cima`, `baixo`, `esquerda`, `direita`), níveis (`LVL 0`, `LVL 1`, `LVL BLK`) e identificar se uma célula de colisão é passável para spawn (aceitando `0`, `LVL 0` e células direcionais não totalmente bloqueadas, e rejeitando `1` e `LVL BLK`).

#### Scenario: Consultar bloqueio em direção específica
- **WHEN** uma célula possui o código `FLAG_DIRECTIONAL | BLOCK_UP`
- **THEN** `is_direction_blocked` retorna `True` para `cima` e `False` para `baixo`, `esquerda` e `direita`

#### Scenario: Identificação de célula passável para spawn
- **WHEN** uma célula contém `0`, `LVL 0` ou um código direcional parcial (ex.: `FLAG_DIRECTIONAL | BLOCK_UP`)
- **THEN** a função pura de verificação de passabilidade em `core/collision.py` retorna `True`

#### Scenario: Rejeição de célula bloqueada total para spawn
- **WHEN** uma célula contém `1` (bloqueio total legado) ou `LVL BLK`
- **THEN** a função pura de verificação de passabilidade em `core/collision.py` retorna `False`

### Requirement: Metadados de tileset e autotile por mapa
O sistema MUST permitir associar opcionalmente `tileset_path`, `autotile_id`, `autotile_path` e `parent_id` a cada mapa em `schemas/map.schema.json` e `core/map_data.py`, mantendo compatibilidade retroativa com mapas antigos que contenham apenas `tileset_id`.

#### Scenario: Mapa antigo sem campos opcionais continua válido
- **WHEN** um mapa legado contendo apenas os campos obrigatórios (`id`, `nome`, `largura`, `altura`, `tamanho_tile`, `tileset_id`, `camadas`, `eventos`) é validado
- **THEN** o mapa é aceito por `schemas/map.schema.json`

#### Scenario: Mapa com tileset e autotile próprios é preservado ao redimensionar
- **WHEN** um mapa com `tileset_path` e `autotile_path` definidos é redimensionado via `resize_map`
- **THEN** o mapa retornado mantém `tileset_path`, `autotile_path` e `autotile_id` intactos e continua válido no schema

### Requirement: Hierarquia de mapas no projeto
O sistema MUST persistir a relação macro/micro região (mapas filhos dentro de mapas pais) em `schemas/project.schema.json` (campo opcional `mapas` com `id`, `nome`, `parent_id`, `arquivo`) e fornecer operações puras em `core/project_data.py` para adicionar, atualizar e remover mapas com validação.

#### Scenario: Adicionar mapa raiz e submapa
- **WHEN** um mapa raiz (`parent_id=None`) e um submapa (`parent_id=id_do_pai`) são adicionados ao projeto
- **THEN** o projeto permanece válido contra `schemas/project.schema.json` e preserva a relação pai/filho ao salvar e recarregar em UTF-8

#### Scenario: Impedir remoção do único mapa do projeto
- **WHEN** o usuário tenta remover o único mapa existente em `core/project_data.py`
- **THEN** o sistema levanta `ValueError` e mantém o mapa intacto

### Requirement: Endereçamento e bitmask de autotile isolado por terreno
O sistema MUST separar estritamente os índices de autotile (`tile_id >= AUTOTILE_ID_BASE`) dos tiles comuns (`0 <= tile_id < AUTOTILE_ID_BASE`) e calcular o bitmask de **8 vizinhos** (4 ortogonais: N, E, S, W + 4 diagonais: NE, SE, SW, NW, onde cada bit diagonal só é ativado quando os dois vizinhos ortogonais adjacentes também pertencem ao mesmo terreno) considerando exclusivamente vizinhos pertencentes ao mesmo bloco vertical de terreno (`terrain_index`), sem conectar terrenos diferentes nem tiles comuns. Tiles comuns na faixa `0..31` MUST NOT acionar fallback para a faixa legada `TERRAIN_BASE_TILE_IDS` durante pintura em modo autotile. O mapeamento de variantes MUST suportar cantos internos/diagonais na folha vertical infinita de 4 colunas e oferecer fallback seguro para a máscara cardinal (`0..15`) quando uma folha PNG legada de 16 variantes for utilizada.

#### Scenario: Canto interno detectado quando vizinho diagonal está ausente
- **WHEN** um tile de autotile possui todos os vizinhos ortogonais do mesmo terreno, mas o vizinho diagonal `NE` é vazio ou de outro terreno
- **THEN** `core/autotile.py` produz uma máscara/variante distinta da variante totalmente preenchida, representando o canto interno em `NE`

#### Scenario: Vizinho diagonal ignorado sem os dois ortogonais adjacentes
- **WHEN** um tile de autotile possui um vizinho do mesmo terreno apenas na diagonal `NE`, sem os dois ortogonais `N` e `E` do mesmo terreno
- **THEN** o bit diagonal `NE` permanece `0` no cálculo do bitmask

#### Scenario: Cálculo de bitmask não mistura terrenos diferentes
- **WHEN** uma célula do terreno `grama` (`terrain_index = 0`) está adjacente (ortogonal ou diagonalmente) a uma célula do terreno `agua` (`terrain_index = 1`) ou a um tile comum
- **THEN** os bits correspondentes a esses vizinhos permanecem `0` e apenas vizinhos do terreno `grama` ativam bits de conexão

#### Scenario: Endereçamento em folha de autotile infinita na vertical com cantos internos
- **WHEN** um tile pertence ao terreno `terrain_index = k` (para qualquer `k >= 0`) e variante `variant_index` mapeada pelo bitmask 8-vizinhos
- **THEN** o recorte mapeia para `col = variant_index % 4` e `row = k * (AUTOTILE_STRIDE // 4) + (variant_index // 4)` sem limite máximo de blocos verticais

#### Scenario: Tile comum 0..31 não cai na faixa legada de autotile
- **WHEN** o modo de autotile está ativo e o `tile_id` selecionado está na faixa de tiles comuns (`0 <= tile_id < AUTOTILE_ID_BASE`, incluindo `0..31`)
- **THEN** o sistema não converte o tile para `TERRAIN_BASE_TILE_IDS`, não recalcula bitmask sobre vizinhos comuns e mantém o `tile_id` comum intacto

#### Scenario: Cálculo de bitmask não mistura terrenos diferentes
- **WHEN** uma célula do terreno `grama` (`terrain_index = 0`) está adjacente a uma célula do terreno `agua` (`terrain_index = 1`) ou a um tile comum
- **THEN** os bits correspondentes a esses vizinhos permanecem `0` e apenas vizinhos do terreno `grama` ativam bits de conexão

#### Scenario: Endereçamento em folha de autotile infinita na vertical
- **WHEN** um tile pertence ao terreno `terrain_index = k` (para qualquer `k >= 0`) e variante `mask` em `0..15`
- **THEN** o recorte mapeia para `col = mask % 4` e `row = k * 4 + (mask // 4)` sem limite máximo de blocos verticais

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
