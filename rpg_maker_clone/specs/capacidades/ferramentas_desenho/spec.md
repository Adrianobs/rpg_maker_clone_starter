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

### Requirement: Recálculo em lote de autotile para formas geométricas, balde e borracha
O sistema MUST fornecer em `core/autotile.py` e `core/drawing_tools.py` operações puras para:
1. **Remoção com recálculo de vizinhos:** ao apagar uma ou mais células (clique, traço contínuo ou retângulo), atualizar os bitmasks de todos os vizinhos ortogonais e diagonais de autotile afetados.
2. **Rasterização em lote para formas geométricas:** ao preencher conjuntos de células gerados por `rectangle`, `circle`, `triangle` ou `polygon` com autotile, gravar primeiro todas as células da forma na matriz e somente depois recalcular os bitmasks de todas as células da forma e seus vizinhos afetados, retornando todas as alterações para agrupamento em uma única operação no `UndoRedoStack`.
3. **Preenchimento em lote para balde (flood fill):** ao aplicar `apply_bucket` com um autotile (`tile_id >= AUTOTILE_ID_BASE`), identificar e preencher primeiro toda a região conectada na matriz lógica (sem tratar cada célula como um clique isolado) e somente depois recalcular os bitmasks de todas as células preenchidas e de seus vizinhos ortogonais e diagonais do mesmo terreno, retornando todas as alterações para agrupamento em uma única operação no `UndoRedoStack`.

#### Scenario: Remoção de tile de autotile recalcula vizinhos ortogonais e diagonais
- **WHEN** uma célula central de um bloco 3×3 de autotile é apagada para `-1`
- **THEN** todos os 8 vizinhos (ortogonais e diagonais) do mesmo terreno têm seus bitmasks recalculados para refletir a ausência do centro

#### Scenario: Rasterização em lote de forma geométrica evita bordas internas isoladas
- **WHEN** um retângulo ou círculo de autotile é aplicado em lote sobre uma região vazia
- **THEN** os tiles internos da forma recebem bitmask de preenchimento interno e os tiles da borda recebem bitmasks coerentes com a forma completa, sem aspecto de cliques isolados

#### Scenario: Desfazer operação em lote reverte forma e vizinhos
- **WHEN** uma operação de borracha ou forma geométrica com autotile é aplicada ao lado de tiles existentes e o usuário aciona desfazer
- **THEN** tanto as células desenhadas/apagadas quanto todos os vizinhos recalculados retornam exatamente aos seus valores anteriores

#### Scenario: Balde com autotile em área fechada calcula centro e bordas em lote
- **WHEN** `apply_bucket` é executado com um `tile_id >= AUTOTILE_ID_BASE` dentro de uma área vazia fechada (ex.: 3×3 ou maior cercada por outro tile)
- **THEN** toda a região conectada é preenchida em lote antes do recálculo de bitmask, as células internas recebem bitmask de preenchimento completo (todas as conexões ativas) e as células de borda/canto recebem máscaras externas coerentes

#### Scenario: Balde com autotile conecta vizinhos do mesmo terreno e isola terrenos diferentes
- **WHEN** `apply_bucket` preenche com autotile uma região adjacente a tiles já existentes do mesmo terreno e a tiles de outro terreno (ou tiles comuns)
- **THEN** os vizinhos ortogonais e diagonais do mesmo terreno têm seus bitmasks recalculados para conectar à nova região, enquanto tiles de outros terrenos ou tiles comuns permanecem inalterados

#### Scenario: Desfazer balde com autotile reverte região e vizinhos em passo único
- **WHEN** uma operação de balde com autotile é aplicada e o usuário aciona desfazer no `UndoRedoStack`
- **THEN** todas as células preenchidas na região conectada e todos os vizinhos recalculados retornam exatamente aos valores anteriores em um único passo
