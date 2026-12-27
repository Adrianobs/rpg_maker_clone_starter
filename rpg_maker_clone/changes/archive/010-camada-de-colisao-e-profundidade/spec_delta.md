# Spec Delta: 010-camada-de-colisao-e-profundidade

Capacidades afetadas:
- `specs/capacidades/core_dados/spec.md`
- `specs/capacidades/editor_interface/spec.md`
- `specs/capacidades/runtime_navegacao/spec.md`

## ADDED Requirements

### Requirement: Camada dedicada de colisão no mapa (`core_dados`)
O sistema MUST suportar a propriedade opcional `colisao` no contrato de mapa (`schemas/map.schema.json`) como matriz 2D `altura x largura` de inteiros `0` (passável) e `1` (bloqueado), mantendo compatibilidade retroativa com mapas antigos sem o campo.

#### Scenario: Criação de mapa com matriz de colisão inicial
- **WHEN** um novo mapa é criado em `core/map_data.py`
- **THEN** o mapa contém a matriz `colisao` de dimensões `altura x largura` preenchida com `0` e passa na validação de `schemas/map.schema.json`

#### Scenario: Redimensionamento preserva a matriz de colisão
- **WHEN** um mapa com células bloqueadas em `colisao` é redimensionado para dimensões maiores ou menores via `resize_map`
- **THEN** as células na região comum são preservadas, novas células recebem `0` ao expandir, excedentes são recortados ao reduzir e o mapa permanece válido no schema

### Requirement: Modo de edição visual de colisão no editor (`editor_interface`)
O sistema MUST oferecer uma ação/modo **Editar Colisão** no `editor/` que exibe um overlay semitransparente sobre células bloqueadas e permite pintar/apagar a matriz `colisao` com `lápis`, `borracha` e `retângulo` sem alterar as 5 camadas visuais de tiles.

#### Scenario: Pintar e apagar colisão sem alterar tiles
- **WHEN** o usuário ativa **Editar Colisão** e usa `lápis`, `borracha` ou `retângulo` sobre células do canvas
- **THEN** apenas `map_data["colisao"]` é atualizado com `1` ou `0`, enquanto `map_data["camadas"]` permanece inalterado

## MODIFIED Requirements

### Requirement: Persistência de mapa com 5 camadas (`core_dados`)
O sistema MUST criar, salvar e carregar mapas em UTF-8 contendo exatamente 5 camadas, adotando em novos mapas o padrão de profundidade: 2 camadas `abaixo_jogador`, 1 camada `mesma_altura` e 2 camadas `acima_jogador`.

#### Scenario: Profundidade padrão em novos mapas
- **WHEN** um novo mapa é criado em `core/map_data.py`
- **THEN** as camadas 0 e 1 têm `posicao_vertical = "abaixo_jogador"`, a camada 2 tem `"mesma_altura"` e as camadas 3 e 4 têm `"acima_jogador"`

#### Scenario: Compatibilidade retroativa de profundidade
- **WHEN** um mapa existente contendo apenas `"abaixo_jogador"` e `"acima_jogador"` e sem `colisao` é validado
- **THEN** o mapa continua sendo aceito por `schemas/map.schema.json`

### Requirement: Colisão contínua por caixa delimitadora (`runtime_navegacao`)
O sistema MUST detectar e bloquear movimento por caixa delimitadora (`AABB`) contra células marcadas como bloqueadas (`1`) na matriz `colisao` do mapa (quando presente), além de tiles sólidos e eventos bloqueantes, sem exibir overlay de colisão durante o jogo.

#### Scenario: Bloqueio por célula marcada em colisao
- **WHEN** o jogador se move em direção a uma célula marcada com `1` em `map_data["colisao"]`
- **THEN** a posição final do jogador para no limite da caixa delimitadora da célula, sem atravessá-la

#### Scenario: Liberação por célula passável em colisao
- **WHEN** o jogador se move sobre uma célula marcada com `0` em `map_data["colisao"]`
- **THEN** o movimento prossegue livremente sem bloqueio

### Requirement: Ordenação vertical das 5 camadas (`runtime_navegacao`)
O sistema MUST renderizar as 5 camadas respeitando a ordem: `abaixo_jogador` antes do jogador, `mesma_altura` na mesma etapa do jogador/eventos e `acima_jogador` depois do jogador.

#### Scenario: Ordem de desenho com camada mesma_altura
- **WHEN** o renderizador desenha um mapa contendo camadas `abaixo_jogador`, `mesma_altura` e `acima_jogador`
- **THEN** a ordem de renderização respeita os três grupos de profundidade sem exibir o overlay de colisão
