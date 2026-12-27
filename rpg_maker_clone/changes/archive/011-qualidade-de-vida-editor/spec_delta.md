# Spec Delta: 011-qualidade-de-vida-editor

## Capacidade: `ferramentas_desenho`

### ADDED Requirements

#### Requirement: Cópia e colagem retangular de região em múltiplas camadas
O sistema MUST permitir recortar uma região retangular de uma ou mais camadas do mapa e carimbar/colar essa estrutura em outra posição, respeitando os limites do mapa e camadas travadas, e agrupando toda a colagem em uma única operação de desfazer/refazer.

##### Scenario: Copiar e colar estrutura em múltiplas camadas com undo único
- **WHEN** o usuário seleciona uma região retangular contendo tiles em múltiplas camadas, copia a região e a cola em outra coordenada válida
- **THEN** os tiles são replicados nas camadas correspondentes dentro dos limites do mapa, e um único comando desfazer reverte toda a colagem ao estado anterior

##### Scenario: Colagem parcial fora dos limites do mapa
- **WHEN** o usuário cola uma região copiada próximo à borda do mapa de modo que parte dela ultrapasse os limites
- **THEN** apenas as células dentro dos limites válidos do mapa são alteradas, sem lançar erro de índice

#### Requirement: Cálculo puro de bitmask para autotile simples
O sistema MUST fornecer em `core/` lógica pura para calcular o bitmask de vizinhos e selecionar automaticamente o índice de borda/canto para terrenos suportados (grama, água ou estrada), sem depender de bibliotecas gráficas.

##### Scenario: Bitmask de tile isolado e tile cercado
- **WHEN** o cálculo de autotile é executado para um tile sem vizinhos do mesmo terreno e para um tile cercado nas direções ortogonais
- **THEN** a função retorna bitmasks distintos correspondentes às variantes de tile isolado e de preenchimento central

---

## Capacidade: `editor_interface`

### ADDED Requirements

#### Requirement: Conta-gotas (Eyedropper) no canvas
O sistema MUST permitir copiar o tile sob o cursor no canvas usando clique com o botão direito ou `Alt + clique` esquerdo, selecionando automaticamente esse `tile_id` no pincel/paleta.

##### Scenario: Conta-gotas na camada ativa
- **WHEN** o usuário clica com o botão direito (ou `Alt + clique`) em uma célula onde a camada ativa possui um tile válido
- **THEN** o `tile_id` da camada ativa é copiado para o pincel e selecionado na paleta

##### Scenario: Fallback para primeira camada visível não vazia
- **WHEN** o usuário usa o conta-gotas em uma célula vazia na camada ativa, mas há um tile em outra camada visível
- **THEN** o `tile_id` da primeira camada visível não vazia (na ordem de renderização apropriada) é copiado para o pincel e selecionado na paleta

#### Requirement: Zoom e Pan no canvas
O sistema MUST suportar zoom via `Ctrl + roda do mouse` com limites seguros de escala e navegação (pan) arrastando com o botão do meio do mouse ou `Espaço + arraste`.

##### Scenario: Zoom com limites seguros
- **WHEN** o usuário gira a roda do mouse pressionando `Ctrl` repetidamente para aumentar ou reduzir o zoom
- **THEN** a escala do canvas é atualizada respeitando os limites mínimo e máximo configurados sem quebrar a renderização

##### Scenario: Pan com botão do meio ou Espaço + arraste
- **WHEN** o usuário arrasta o mouse no canvas usando o botão do meio ou segurando `Espaço`
- **THEN** o deslocamento da visualização (pan) acompanha o arraste sem pintar nem apagar tiles

#### Requirement: Grade alternável e atalhos de teclado
O sistema MUST oferecer atalhos de teclado no editor: `G` para alternar a visibilidade da grade, `B` para pincel, `E` para borracha, `F` para balde, `Ctrl+Z` para desfazer e `Ctrl+Y` para refazer.

##### Scenario: Alternar grade com tecla G
- **WHEN** o usuário pressiona a tecla `G` com o editor focado
- **THEN** o estado de exibição da grade no canvas é alternado

##### Scenario: Troca de ferramentas e histórico por atalho
- **WHEN** o usuário pressiona `B`, `E`, `F`, `Ctrl+Z` ou `Ctrl+Y`
- **THEN** a ferramenta ativa muda para pincel, borracha ou balde, ou a última operação é desfeita/refeita respectivamente

#### Requirement: Minimapa / Visão geral do mapa
O sistema MUST exibir um minimapa com a visão geral do mapa inteiro e um retângulo indicando a área visível atual do canvas.

##### Scenario: Atualização do retângulo de viewport no minimapa
- **WHEN** o usuário altera o zoom ou faz pan no canvas
- **THEN** o retângulo de área visível no minimapa é atualizado para refletir a porção exibida

#### Requirement: Modo opcional de autotile ao pintar
O sistema MUST oferecer um modo opcional no editor que, quando ativado, usa o cálculo de autotile de `core/` para ajustar automaticamente bordas e cantos ao pintar grama, água ou estrada.

##### Scenario: Pintar com autotile ativado
- **WHEN** o usuário ativa o modo autotile e pinta tiles adjacentes de um terreno suportado (grama, água ou estrada)
- **THEN** os tiles pintados e seus vizinhos afetados recebem automaticamente os índices de borda/canto correspondentes

### MODIFIED Requirements

#### Requirement: Canvas integrado às ferramentas geométricas e desfazer/refazer
O sistema MUST manter as ferramentas existentes e passar a integrar conta-gotas, grade alternável, zoom/pan, copiar/colar região em múltiplas camadas (como operação única no histórico) e modo opcional de autotile.

##### Scenario: Colar região e desfazer em um único passo
- **WHEN** o usuário cola uma região copiada de múltiplas camadas no canvas e pressiona `Ctrl+Z`
- **THEN** todas as alterações feitas pela colagem são revertidas em um único passo do histórico
