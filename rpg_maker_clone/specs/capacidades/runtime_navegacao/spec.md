# Especificação Viva: Runtime e Navegação

## Requirements

### Requirement: Loop principal com passo fixo
O sistema MUST executar o loop principal em `pygame-ce` usando passo fixo (`fixed timestep`) e cálculo de `delta time`, separando atualização de estado da renderização.

#### Scenario: Avanço determinístico com passo fixo
- **WHEN** o loop recebe um `delta time` acumulado correspondente a múltiplos passos fixos
- **THEN** o método de atualização é chamado com o valor constante do passo fixo até consumir o tempo acumulado

### Requirement: Movimento em 8 direções normalizado
O sistema MUST movimentar o jogador em 8 direções usando coordenadas em ponto flutuante e normalizando o vetor diagonal para que a velocidade diagonal seja igual à velocidade ortogonal.

#### Scenario: Comparação entre movimento ortogonal e diagonal
- **WHEN** o jogador segura apenas a tecla direita por um tempo fixo e, em outro teste idêntico, segura direita e baixo simultaneamente pelo mesmo tempo
- **THEN** a distância euclidiana percorrida no movimento diagonal coincide com a distância do movimento ortogonal (dentro de tolerância numérica de ponto flutuante)

### Requirement: Colisão contínua por caixa delimitadora
O sistema MUST detectar e bloquear movimento por caixa delimitadora (`AABB`) contra células marcadas como bloqueadas (`1` ou `LVL BLK`), além de respeitar máscaras direcionais de `colisao` permitindo entrada/saída apenas nas direções liberadas, sem exibir overlay de colisão durante o jogo.

#### Scenario: Bloqueio apenas na direção proibida
- **WHEN** o jogador se move em direção a uma célula que bloqueia apenas a entrada/passagem em uma direção específica
- **THEN** o movimento é bloqueado na direção proibida e permitido na direção liberada

#### Scenario: Compatibilidade com bloqueio total legado
- **WHEN** o jogador se move em direção a uma célula marcada com `1` em `map_data["colisao"]`
- **THEN** o movimento é bloqueado em todas as direções, preservando o comportamento legado

### Requirement: Ordenação vertical das 5 camadas
O sistema MUST renderizar as 5 camadas respeitando a ordem: `abaixo_jogador` antes do jogador, `mesma_altura` na mesma etapa do jogador/eventos e `acima_jogador` depois do jogador.

#### Scenario: Ordem de desenho com camada mesma_altura
- **WHEN** o renderizador desenha um mapa contendo camadas `abaixo_jogador`, `mesma_altura` e `acima_jogador`
- **THEN** a ordem de renderização respeita os três grupos de profundidade sem exibir o overlay de colisão

#### Scenario: Ordem de desenho das camadas
- **WHEN** o renderizador desenha um quadro com mapa de 5 camadas e o jogador
- **THEN** todas as camadas `abaixo_jogador` são desenhadas antes do jogador e todas as camadas `acima_jogador` são desenhadas depois do jogador

### Requirement: Interpretador sequencial de eventos e condicionais no runtime
O sistema MUST avaliar condições das páginas e executar sequencialmente a lista de comandos JSON do evento no `runtime/` (`pygame-ce`).

#### Scenario: Execução condicional baseada em variável
- **WHEN** o interpretador executa um evento cuja condição de página depende de uma variável tipada
- **THEN** apenas a página com condição satisfeita executa seus comandos sequencialmente e atualiza o estado esperado

### Requirement: Watchdogs de segurança no runtime
O sistema MUST monitorar loops infinitos em eventos, travamentos de renderização e corrupção de estado das variáveis em `runtime/`, levantando `WatchdogViolation` quando um limite for violado.

#### Scenario: Detecção de loop infinito em evento
- **WHEN** a execução de um evento ultrapassa o limite máximo de passos configurado no watchdog
- **THEN** o watchdog interrompe a execução e levanta `WatchdogViolation`

#### Scenario: Detecção de travamento de renderização
- **WHEN** o tempo decorrido desde o último quadro excede `max_frame_stall_seconds`
- **THEN** o watchdog de renderização detecta o travamento e levanta `WatchdogViolation`

#### Scenario: Detecção de corrupção de estado das variáveis
- **WHEN** o estado das variáveis tipadas contém um valor incompatível com o tipo declarado ou fora do schema
- **THEN** o watchdog de integridade levanta `WatchdogViolation`

### Requirement: Carregamento e fatiamento de tileset PNG no runtime
O sistema MUST carregar e fatiar tanto `tileset_path` quanto `autotile_path` em **32×32** (ou no `tamanho_tile` do mapa) preservando o canal alfa RGBA, validando dimensões múltiplas de `tamanho_tile` e resolvendo `tile_id >= AUTOTILE_ID_BASE` a partir da folha de autotile vertical, mantendo fallback seguro quando qualquer PNG estiver ausente.

#### Scenario: Renderização headless de tileset e autotile RGBA em 32×32
- **WHEN** o runtime executa com `SDL_VIDEODRIVER=dummy` carregando um mapa `32×32` com `tileset_path` e `autotile_path` RGBA válidos
- **THEN** tiles comuns e autotiles são renderizados com transparência real nas 5 camadas e o processo encerra sem erro

#### Scenario: Fallback seguro quando autotile_path está ausente
- **WHEN** um mapa referencia um `autotile_path` inexistente durante a execução do runtime
- **THEN** o runtime aplica fallback seguro (placeholder) para os tiles de autotile sem interromper a renderização

#### Scenario: Renderização de camadas com tiles PNG em modo headless
- **WHEN** o runtime executa em modo headless (`SDL_VIDEODRIVER=dummy`) com um PNG válido e um mapa de 5 camadas
- **THEN** os tiles são carregados e fatiados corretamente e o renderizador desenha as camadas `abaixo_jogador` antes do jogador e `acima_jogador` depois do jogador sem erro

#### Scenario: Fallback seguro na ausência do PNG no runtime
- **WHEN** o arquivo PNG do tileset não existe no caminho esperado durante a execução do runtime
- **THEN** o runtime aplica fallback seguro (placeholder sólido) e continua a renderização das camadas sem falhar

### Requirement: Ponto de entrada executável via módulo CLI (`python -m runtime`)
O sistema MUST expor `runtime/__main__.py` aceitando `--map <arquivo.json>`, `--variables <arquivo.json>` opcional e `--max-frames <N>` opcional para execução isolada via **Teste Rápido** e validação headless (`SDL_VIDEODRIVER=dummy`). O sistema MUST utilizar `move_with_map_collision` no loop principal de `runtime/__main__.py` para aplicar colisão contínua e direcional real durante a navegação do jogador, e `_find_spawn_position` MUST aceitar qualquer célula passável (`0`, `LVL 0` e células com máscara direcional não totalmente bloqueadas), rejeitando apenas células de bloqueio total (`1` ou `LVL BLK`).

#### Scenario: Execução isolada de mapa e variáveis em modo headless
- **WHEN** `python -m runtime --map map.json --variables variables.json --max-frames 3` é executado com `SDL_VIDEODRIVER=dummy`
- **THEN** o runtime carrega o mapa e as variáveis em UTF-8, renderiza as camadas sem overlay de colisão e encerra com código `0`

#### Scenario: Colisão direcional aplicada no runtime CLI
- **WHEN** `runtime/__main__.py` executa com um mapa contendo células com colisão direcional (`16..31`) ou níveis (`LVL 1`, `LVL BLK`)
- **THEN** o movimento do jogador é resolvido via `move_with_map_collision`, bloqueando passagens nas direções proibidas e permitindo nas direções liberadas

#### Scenario: Spawn do jogador aceita células passáveis além de 0
- **WHEN** `_find_spawn_position` busca uma posição inicial em um mapa onde as primeiras células disponíveis possuem `LVL 0` ou máscara direcional passável (e células bloqueadas possuem `1` ou `LVL BLK`)
- **THEN** o spawn é posicionado em uma célula passável válida sem falhar por exigir estritamente `== 0`
