# Spec Delta: Tileset Visual em PNG (`008-tileset-imagem-png`)

## Capacidade: `editor_interface` (`specs/capacidades/editor_interface/spec.md`)

### ADDED Requirements

#### Requirement: Paleta de tileset vertical baseada em PNG com rolagem
O sistema MUST exibir na paleta do editor os recortes reais de um tileset PNG com largura fixa em múltiplos de `tamanho_tile` e altura dinâmica múltipla de `tamanho_tile`, usando barra de rolagem vertical (`QScrollArea`) quando a altura exceder a área visível.

##### Scenario: Carregamento e exibição de tileset PNG válido
- **WHEN** o editor carrega um mapa cujo `tileset_id` aponta para um PNG válido com dimensões múltiplas de `tamanho_tile`
- **THEN** a paleta exibe os recortes fatiados por índice (`col = tile_id % cols`, `row = tile_id // cols`) com rolagem vertical e permite selecionar qualquer tile válido

##### Scenario: Fallback seguro quando o PNG não existe
- **WHEN** o arquivo PNG referente ao `tileset_id` não existe ou falha ao carregar
- **THEN** o editor não lança exceção não tratada e exibe um fallback visual seguro na paleta e no canvas

#### Requirement: Renderização de tiles reais no canvas do editor
O sistema MUST desenhar os tiles das 5 camadas no canvas do editor usando os recortes reais do PNG carregado, respeitando a visibilidade e a opacidade de cada camada.

##### Scenario: Pintura com tile real do PNG no canvas
- **WHEN** o usuário seleciona um tile na paleta PNG e pinta em uma camada visível e desbloqueada
- **THEN** o canvas exibe o recorte real correspondente àquele `tile_id` na célula pintada

---

## Capacidade: `runtime_navegacao` (`specs/capacidades/runtime_navegacao/spec.md`)

### ADDED Requirements

#### Requirement: Carregamento e fatiamento de tileset PNG no runtime
O sistema MUST carregar no `runtime/` (`pygame-ce`) o mesmo PNG de tileset utilizado pelo editor, validando dimensões múltiplas de `tamanho_tile` e fatiando os tiles por índice (`col = tile_id % cols`, `row = tile_id // cols`) para renderizar as 5 camadas.

##### Scenario: Renderização de camadas com tiles PNG em modo headless
- **WHEN** o runtime executa em modo headless (`SDL_VIDEODRIVER=dummy`) com um PNG válido e um mapa de 5 camadas
- **THEN** os tiles são carregados e fatiados corretamente e o renderizador desenha as camadas `abaixo_jogador` antes do jogador e `acima_jogador` depois do jogador sem erro

##### Scenario: Fallback seguro na ausência do PNG no runtime
- **WHEN** o arquivo PNG do tileset não existe no caminho esperado durante a execução do runtime
- **THEN** o runtime aplica fallback seguro (placeholder sólido) e continua a renderização das camadas sem falhar
