# Spec Delta 004

## ADDED Requirements

### Requirement: Modo de edição de eventos sobreposto ao mapa
O sistema MUST permitir alternar para um modo de edição de eventos sobreposto às camadas do mapa no editor, selecionando e posicionando eventos nas células.

#### Scenario: Criação e seleção de evento na célula
- **WHEN** o usuário ativa o modo de eventos e clica em uma célula do canvas
- **THEN** um evento é selecionado ou criado naquela coordenada sem alterar os tiles das camadas

### Requirement: Inspetor visual de evento e editor no-code de páginas
O sistema MUST oferecer um inspetor visual com sprite, posição inicial, direção, rota de movimento manual, páginas condicionais e construtor visual de comandos no-code em JSON.

#### Scenario: Edição de comando no-code em JSON
- **WHEN** o usuário adiciona um comando visual de alteração de variável em uma página do evento
- **THEN** a lista de comandos JSON da página contém o comando estruturado sem código textual livre

### Requirement: Gerenciamento global de variáveis tipadas
O sistema MUST fornecer interface para criar, nomear, tipar e filtrar variáveis globais integrando com `core/variables.py`.

#### Scenario: Criação e filtragem de variáveis por tipo
- **WHEN** o usuário cria uma variável tipada no gerenciador e aplica um filtro por tipo
- **THEN** apenas as variáveis compatíveis com o filtro são exibidas

### Requirement: Interpretador sequencial de eventos e condicionais no runtime
O sistema MUST avaliar condições das páginas e executar sequencialmente a lista de comandos JSON do evento no `runtime/` (`pygame-ce`).

#### Scenario: Execução condicional baseada em variável
- **WHEN** o interpretador executa um evento cuja condição de página depende de uma variável tipada
- **THEN** apenas a página com condição satisfeita executa seus comandos sequencialmente e atualiza o estado esperado
