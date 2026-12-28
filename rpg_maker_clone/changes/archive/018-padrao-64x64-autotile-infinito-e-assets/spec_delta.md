# Spec Delta: 018-padrao-64x64-autotile-infinito-e-assets

## core_dados

### MODIFIED Requirements

#### Requirement: Persistência de mapa com 5 camadas
O sistema MUST criar novos mapas com `tamanho_tile = 64` por padrão (mantendo compatibilidade retroativa no schema para `16`, `32`, `48` e `64`), contendo exatamente 5 camadas em UTF-8, `tileset_id` padrão `"tileset_padrao"` e profundidade padrão (2 `abaixo_jogador`, 1 `mesma_altura`, 2 `acima_jogador`).

##### Scenario: Novo mapa usa tamanho_tile 64 por padrão
- **WHEN** um novo mapa é criado em `core/map_data.py` sem especificar `tamanho_tile`
- **THEN** o mapa retornado possui `tamanho_tile == 64` e é válido em `schemas/map.schema.json`

##### Scenario: Compatibilidade retroativa com mapas legados
- **WHEN** um mapa legado com `tamanho_tile == 32` (ou `16`/`48`) é validado
- **THEN** o mapa continua sendo aceito por `schemas/map.schema.json`

### ADDED Requirements

#### Requirement: Endereçamento e bitmask de autotile isolado por terreno
O sistema MUST separar os índices de autotile (`tile_id >= AUTOTILE_ID_BASE`) dos tiles comuns (`0 <= tile_id < AUTOTILE_ID_BASE`) e calcular o bitmask cardinal (`0..15`) considerando exclusivamente vizinhos pertencentes ao mesmo bloco vertical de terreno (`terrain_index`), sem conectar terrenos diferentes nem tiles comuns.

##### Scenario: Cálculo de bitmask não mistura terrenos diferentes
- **WHEN** uma célula do terreno `grama` (`terrain_index = 0`) está adjacente a uma célula do terreno `agua` (`terrain_index = 1`) ou a um tile comum
- **THEN** os bits correspondentes a esses vizinhos permanecem `0` e apenas vizinhos do terreno `grama` ativam bits de conexão

##### Scenario: Endereçamento em folha de autotile infinita na vertical
- **WHEN** um tile pertence ao terreno `terrain_index = k` (para qualquer `k >= 0`) e variante `mask` em `0..15`
- **THEN** o recorte mapeia para `col = mask % 4` e `row = k * 4 + (mask // 4)` sem limite máximo de blocos verticais

## editor_interface

### MODIFIED Requirements

#### Requirement: Modo opcional de autotile ao pintar
O sistema MUST oferecer paleta/seleção separada para a **folha de autotile infinita na vertical** (`autotile_path`) em 64×64 com transparência RGBA e, quando o modo de autotile estiver ativo, aplicar o bitmask isolado por terreno ao pintar com clique, arraste contínuo ou retângulo, sem puxar tiles vizinhos de outros tipos.

##### Scenario: Pintura com autotile preserva isolamento entre terrenos
- **WHEN** o usuário pinta uma linha ou retângulo com um terreno de autotile encostando em outro terreno diferente
- **THEN** cada terreno atualiza suas bordas apenas com vizinhos do próprio terreno

##### Scenario: Rolagem vertical na folha de autotile
- **WHEN** a folha de autotile contém múltiplos blocos de terreno empilhados verticalmente além da área visível
- **THEN** a paleta exibe barra de rolagem vertical e permite selecionar qualquer terreno disponível

### ADDED Requirements

#### Requirement: Renderização RGBA com transparência real no editor
O sistema MUST renderizar tilesets e folhas de autotile em 64×64 preservando o canal alfa (transparência real) no canvas do editor e no minimapa para elementos de sobreposição (árvores, arbustos, montanhas, cercas, telhados, decorações e bordas orgânicas).

##### Scenario: Camada superior com transparência exibe camada inferior
- **WHEN** um tile RGBA com fundo transparente é pintado em uma camada acima de um tile de piso
- **THEN** os pixels transparentes do tile superior permitem visualizar o piso da camada inferior

## runtime_navegacao

### MODIFIED Requirements

#### Requirement: Carregamento e fatiamento de tileset PNG no runtime
O sistema MUST carregar e fatiar tanto `tileset_path` quanto `autotile_path` em `64×64` (ou no `tamanho_tile` do mapa) preservando o canal alfa RGBA, resolvendo `tile_id >= AUTOTILE_ID_BASE` a partir da folha de autotile e mantendo fallback seguro quando qualquer PNG estiver ausente.

##### Scenario: Renderização headless de tileset e autotile RGBA em 64×64
- **WHEN** o runtime executa com `SDL_VIDEODRIVER=dummy` carregando um mapa `64×64` com `tileset_path` e `autotile_path` RGBA válidos
- **THEN** tiles comuns e autotiles são renderizados com transparência real nas 5 camadas e o processo encerra sem erro

##### Scenario: Fallback seguro quando autotile_path está ausente
- **WHEN** um mapa referencia um `autotile_path` inexistente durante a execução do runtime
- **THEN** o runtime aplica fallback seguro (placeholder) para os tiles de autotile sem interromper a renderização
