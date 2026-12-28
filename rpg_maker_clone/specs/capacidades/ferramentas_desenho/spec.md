# Especificação Viva: Ferramentas de Desenho

## Requirements

### Requirement: Ferramentas geométricas e preenchimento
O sistema MUST implementar lápis/pincel (suportando aplicação pontual, interpolação contínua de linha e agrupamento de traço contínuo em lote), borracha (suportando remoção pontual, interpolação contínua de linha em lote e remoção retangular em lote), balde, retângulo, círculo, triângulo por 3 vértices e polígono livre por lista de vértices apenas na camada ativa. O sistema MUST suportar desfazer e refazer operações em lote para camadas de tiles, matriz de colisão e snapshots completos de mapa.

#### Scenario: Balde em área cercada
- **WHEN** o usuário aplica o balde dentro de uma região fechada por tiles de valor 5
- **THEN** apenas as células internas à região mudam para o novo tile, preservando a borda e as demais camadas

#### Scenario: Polígono e desfazer
- **WHEN** o usuário envia 4 vértices fechando um polígono e em seguida chama desfazer
- **THEN** a camada retorna exatamente à matriz anterior à operação

#### Scenario: Traço contínuo de pincel em lote e desfazer
- **WHEN** o usuário aplica uma sequência contínua de células no mesmo traço de pincel e em seguida aciona desfazer
- **THEN** todas as células alteradas no traço retornam exatamente aos valores anteriores à operação

#### Scenario: Traço contínuo de borracha em lote e desfazer
- **WHEN** o usuário aplica uma sequência contínua de células no mesmo traço de borracha e em seguida aciona desfazer
- **THEN** todas as células alteradas no traço retornam exatamente aos valores anteriores à operação

#### Scenario: Remoção retangular em lote com borracha e desfazer
- **WHEN** o usuário apaga uma região retangular com a borracha e em seguida aciona desfazer
- **THEN** todas as células alteradas dentro do retângulo retornam exatamente aos valores anteriores à operação

### Requirement: Cópia e colagem retangular de região em múltiplas camadas
O sistema MUST permitir recortar uma região retangular de uma ou mais camadas do mapa e carimbar/colar essa estrutura em outra posição, respeitando os limites do mapa e camadas travadas, e agrupando toda a colagem em uma única operação de desfazer/refazer.

#### Scenario: Copiar e colar estrutura em múltiplas camadas com undo único
- **WHEN** o usuário seleciona uma região retangular contendo tiles em múltiplas camadas, copia a região e a cola em outra coordenada válida
- **THEN** os tiles são replicados nas camadas correspondentes dentro dos limites do mapa, e um único comando desfazer reverte toda a colagem ao estado anterior

#### Scenario: Colagem parcial fora dos limites do mapa
- **WHEN** o usuário cola uma região copiada próximo à borda do mapa de modo que parte dela ultrapasse os limites
- **THEN** apenas as células dentro dos limites válidos do mapa são alteradas, sem lançar erro de índice

### Requirement: Cálculo puro de bitmask para autotile simples
O sistema MUST fornecer em `core/` lógica pura para calcular o bitmask de vizinhos e selecionar automaticamente o índice de borda/canto para terrenos suportados (grama, água ou estrada), sem depender de bibliotecas gráficas.

#### Scenario: Bitmask de tile isolado e tile cercado
- **WHEN** o cálculo de autotile é executado para um tile sem vizinhos do mesmo terreno e para um tile cercado nas direções ortogonais
- **THEN** a função retorna bitmasks distintos correspondentes às variantes de tile isolado e de preenchimento central
