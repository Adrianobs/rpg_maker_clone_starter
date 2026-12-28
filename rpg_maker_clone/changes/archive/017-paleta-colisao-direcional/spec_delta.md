# Spec Delta: 017-paleta-colisao-direcional

## `core_dados`

### MODIFIED Requirements

#### Requirement: Camada dedicada de colisão no mapa
O sistema MUST suportar a propriedade opcional `colisao` no contrato de mapa (`schemas/map.schema.json`) como matriz 2D `altura x largura` de inteiros `0..127` representando colisão direcional por bitmask e níveis de camada/bloqueio (`LVL 0`, `LVL 1`, `LVL BLK`), mantendo compatibilidade retroativa com mapas antigos que utilizem apenas `0` (passável), `1` (bloqueado total) ou não possuam o campo.

#### Scenario: Compatibilidade retroativa com valores 0 e 1
- **WHEN** um mapa legado contendo apenas `0` e `1` em `colisao` é validado e decodificado por `core/collision.py`
- **THEN** o mapa é aceito por `schemas/map.schema.json`, `0` é interpretado como livre nas 4 direções e `1` como bloqueio total

#### Scenario: Persistência e redimensionamento com códigos direcionais
- **WHEN** um mapa contendo códigos direcionais (`16..31`) e níveis (`LVL 1`, `LVL BLK`) em `colisao` é redimensionado via `resize_map`
- **THEN** as células na região comum preservam seus códigos exatos, novas células recebem `0` ao expandir, excedentes são recortados ao reduzir e o mapa permanece válido no schema

### ADDED Requirements

#### Requirement: Codificação e decodificação de colisão direcional
O sistema MUST fornecer em `core/collision.py` constantes e funções puras para codificar, decodificar e consultar bloqueios direcionais (`cima`, `baixo`, `esquerda`, `direita`) e níveis (`LVL 0`, `LVL 1`, `LVL BLK`).

#### Scenario: Consultar bloqueio em direção específica
- **WHEN** uma célula possui o código `FLAG_DIRECTIONAL | BLOCK_UP`
- **THEN** `is_direction_blocked` retorna `True` para `cima` e `False` para `baixo`, `esquerda` e `direita`

---

## `editor_interface`

### MODIFIED Requirements

#### Requirement: Modo de edição visual de colisão no editor
O sistema MUST oferecer uma ação/modo **Editar Colisão** (mutuamente exclusiva com **Modo Eventos**) que substitui a paleta de tileset na barra lateral esquerda por uma **paleta dedicada de colisão direcional** gerada programaticamente (`QPainter`/`QPixmap`), exibindo ícones para livre, bloqueio total, combinações nas 4 direções e níveis (`LVL 0`, `LVL 1`, `LVL BLK`). Ao desativar o modo, o editor MUST restaurar automaticamente a paleta de tileset do mapa ativo. O `MapCanvas` MUST renderizar o overlay visual direcional/nível correspondente sobre as células editadas.

#### Scenario: Alternar paleta ao entrar e sair do modo Editar Colisão
- **WHEN** o usuário ativa **Editar Colisão** na toolbar de `EditorMainWindow`
- **THEN** a paleta na barra lateral esquerda passa a exibir os ícones direcionais e de níveis de colisão; ao desativar o modo, a paleta de tileset do mapa ativo é restaurada automaticamente

#### Scenario: Selecionar e pintar tile direcional no canvas
- **WHEN** o usuário está em **Editar Colisão**, seleciona um ícone direcional na paleta e clica em uma célula do canvas
- **THEN** apenas `map_data["colisao"]` recebe o código direcional selecionado, `map_data["camadas"]` permanece inalterado e o overlay do canvas exibe a representação direcional correspondente

---

## `runtime_navegacao`

### MODIFIED Requirements

#### Requirement: Colisão contínua por caixa delimitadora
O sistema MUST detectar e bloquear movimento por caixa delimitadora (`AABB`) contra células marcadas como bloqueadas (`1` ou `LVL BLK`), além de respeitar máscaras direcionais de `colisao` permitindo entrada/saída apenas nas direções liberadas, sem exibir overlay de colisão durante o jogo.

#### Scenario: Bloqueio apenas na direção proibida
- **WHEN** o jogador se move em direção a uma célula que bloqueia apenas a entrada/passagem em uma direção específica
- **THEN** o movimento é bloqueado na direção proibida e permitido na direção liberada

#### Scenario: Compatibilidade com bloqueio total legado
- **WHEN** o jogador se move em direção a uma célula marcada com `1` em `map_data["colisao"]`
- **THEN** o movimento é bloqueado em todas as direções, preservando o comportamento legado
