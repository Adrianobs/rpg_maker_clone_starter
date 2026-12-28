# Especificação Viva: Core de Dados

## Requirements

### Requirement: Persistência de mapa com 5 camadas
O sistema MUST criar, salvar e carregar mapas em UTF-8 contendo exatamente 5 camadas, adotando em novos mapas o `tileset_id` padrão `"tileset_padrao"` e o padrão de profundidade: 2 camadas `abaixo_jogador`, 1 camada `mesma_altura` e 2 camadas `acima_jogador`. O sistema MUST rejeitar arquivos fora do schema com erro explícito.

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
O sistema MUST fornecer em `core/collision.py` constantes e funções puras para codificar, decodificar e consultar bloqueios direcionais (`cima`, `baixo`, `esquerda`, `direita`) e níveis (`LVL 0`, `LVL 1`, `LVL BLK`).

#### Scenario: Consultar bloqueio em direção específica
- **WHEN** uma célula possui o código `FLAG_DIRECTIONAL | BLOCK_UP`
- **THEN** `is_direction_blocked` retorna `True` para `cima` e `False` para `baixo`, `esquerda` e `direita`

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
