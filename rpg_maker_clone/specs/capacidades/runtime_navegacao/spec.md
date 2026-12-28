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
O sistema MUST detectar e bloquear movimento por caixa delimitadora (`AABB`) contra células marcadas como bloqueadas (`1`) na matriz `colisao` do mapa (quando presente), além de tiles sólidos e eventos bloqueantes, sem exibir overlay de colisão durante o jogo.

#### Scenario: Bloqueio por célula marcada em colisao
- **WHEN** o jogador se move em direção a uma célula marcada com `1` em `map_data["colisao"]`
- **THEN** a posição final do jogador para no limite da caixa delimitadora da célula, sem atravessá-la

#### Scenario: Liberação por célula passável em colisao
- **WHEN** o jogador se move sobre uma célula marcada com `0` em `map_data["colisao"]`
- **THEN** o movimento prossegue livremente sem bloqueio

#### Scenario: Bloqueio por tile sólido
- **WHEN** o jogador se move em direção a um tile sólido com velocidade suficiente para alcançá-lo
- **THEN** a posição final do jogador para no limite da caixa delimitadora do tile, sem invadir a área sólida

#### Scenario: Bloqueio por evento bloqueante
- **WHEN** o jogador se move em direção a um evento marcado como bloqueante
- **THEN** a posição final do jogador para no limite da caixa delimitadora do evento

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
O sistema MUST carregar no `runtime/` (`pygame-ce`) o mesmo PNG de tileset utilizado pelo editor, validando dimensões múltiplas de `tamanho_tile` e fatiando os tiles por índice (`col = tile_id % cols`, `row = tile_id // cols`) para renderizar as 5 camadas.

#### Scenario: Renderização de camadas com tiles PNG em modo headless
- **WHEN** o runtime executa em modo headless (`SDL_VIDEODRIVER=dummy`) com um PNG válido e um mapa de 5 camadas
- **THEN** os tiles são carregados e fatiados corretamente e o renderizador desenha as camadas `abaixo_jogador` antes do jogador e `acima_jogador` depois do jogador sem erro

#### Scenario: Fallback seguro na ausência do PNG no runtime
- **WHEN** o arquivo PNG do tileset não existe no caminho esperado durante a execução do runtime
- **THEN** o runtime aplica fallback seguro (placeholder sólido) e continua a renderização das camadas sem falhar

### Requirement: Ponto de entrada executável via módulo CLI (`python -m runtime`)
O sistema MUST expor `runtime/__main__.py` aceitando `--map <arquivo.json>`, `--variables <arquivo.json>` opcional e `--max-frames <N>` opcional para execução isolada via **Teste Rápido** e validação headless (`SDL_VIDEODRIVER=dummy`).

#### Scenario: Execução isolada de mapa e variáveis em modo headless
- **WHEN** `python -m runtime --map map.json --variables variables.json --max-frames 3` é executado com `SDL_VIDEODRIVER=dummy`
- **THEN** o runtime carrega o mapa e as variáveis em UTF-8, renderiza as camadas sem overlay de colisão e encerra com código `0`
