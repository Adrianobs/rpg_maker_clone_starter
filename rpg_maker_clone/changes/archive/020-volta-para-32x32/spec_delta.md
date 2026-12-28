# Spec Delta: 020-volta-para-32x32

## MODIFIED Requirements

### Requirement: Persistência de mapa com 5 camadas (`core_dados`)
O sistema MUST criar, salvar e carregar mapas em UTF-8 com `tamanho_tile = 32` por padrão (mantendo compatibilidade retroativa no schema para `16`, `32`, `48` e `64`), contendo exatamente 5 camadas, adotando em novos mapas o `tileset_id` padrão `"tileset_padrao"`, mantendo `DEFAULT_LAYER_SPECS` consolidado como fonte única de verdade em `core/map_data.py`, centralizando a resolução de caminhos relativos de PNG (`tileset_path`, `autotile_path`, `tileset_id`) em `core/tileset.py` utilizando `pathlib.Path`, e adotando o padrão de profundidade: 2 camadas `abaixo_jogador`, 1 camada `mesma_altura` e 2 camadas `acima_jogador`. O sistema MUST rejeitar arquivos fora do schema com erro explícito.

#### Scenario: Novo mapa usa tamanho_tile 32 por padrão
- **WHEN** um novo mapa é criado em `core/map_data.py` sem especificar `tamanho_tile`
- **THEN** o mapa retornado possui `tamanho_tile == 32` e é válido em `schemas/map.schema.json`

#### Scenario: Compatibilidade retroativa com mapas legados
- **WHEN** um mapa legado com `tamanho_tile == 64` (ou `16`/`48`) é validado
- **THEN** o mapa continua sendo aceito por `schemas/map.schema.json`

### Requirement: Modo opcional de autotile ao pintar (`editor_interface`)
O sistema MUST oferecer paleta/seleção separada para a **folha de autotile infinita na vertical** (`autotile_path`) em **32×32** com transparência RGBA e, quando o modo de autotile estiver ativo, aplicar a lógica de autotile exclusivamente quando o tile selecionado pertencer à folha de autotile (`tile_id >= AUTOTILE_ID_BASE`), aplicando o bitmask isolado por terreno ao pintar com clique, arraste contínuo ou retângulo, sem puxar tiles vizinhos de outros tipos.

#### Scenario: Paleta e autotile operam em 32×32 por padrão
- **WHEN** o editor carrega um mapa novo padrão sem especificar `tamanho_tile`
- **THEN** a paleta de tileset, a paleta de autotile e o canvas recortam e exibem tiles em `32×32` pixels

### Requirement: Renderização RGBA com transparência real no editor (`editor_interface`)
O sistema MUST renderizar tilesets e folhas de autotile em **32×32** preservando o canal alfa (transparência real) no canvas do editor e no minimapa para elementos de sobreposição (árvores, arbustos, montanhas, cercas, telhados, decorações e bordas orgânicas).

#### Scenario: Camada superior com transparência exibe camada inferior em 32×32
- **WHEN** um tile RGBA `32×32` com fundo transparente é pintado em uma camada acima de um tile de piso
- **THEN** os pixels transparentes do tile superior permitem visualizar o piso da camada inferior

### Requirement: Carregamento e fatiamento de tileset PNG no runtime (`runtime_navegacao`)
O sistema MUST carregar e fatiar tanto `tileset_path` quanto `autotile_path` em **32×32** (ou no `tamanho_tile` do mapa) preservando o canal alfa RGBA, validando dimensões múltiplas de `tamanho_tile` e resolvendo `tile_id >= AUTOTILE_ID_BASE` a partir da folha de autotile vertical, mantendo fallback seguro quando qualquer PNG estiver ausente.

#### Scenario: Renderização headless de tileset e autotile RGBA em 32×32
- **WHEN** o runtime executa com `SDL_VIDEODRIVER=dummy` carregando um mapa `32×32` com `tileset_path` e `autotile_path` RGBA válidos
- **THEN** tiles comuns e autotiles são renderizados com transparência real nas 5 camadas e o processo encerra sem erro
