# Especificação Viva: Interface do Editor

## Requirements

### Requirement: Janela principal redimensionável para monitores wide e ultrawide
O sistema MUST exibir uma janela principal em `PySide6` usando `QSplitter` com painéis redimensionáveis para paleta de tileset, canvas central, lista de 5 camadas e inspetor.

#### Scenario: Redimensionamento de divisores
- **WHEN** o usuário redimensiona o `QSplitter` horizontal entre a paleta, o canvas e o painel lateral
- **THEN** as larguras dos painéis são atualizadas sem colapsar ou quebrar o layout da janela

### Requirement: Seletor das 5 camadas com controles de edição
O sistema MUST permitir selecionar qualquer uma das 5 camadas e controlar sua visibilidade, opacidade e trava de edição.

#### Scenario: Bloqueio de edição em camada travada
- **WHEN** o usuário ativa a trava de edição em uma camada e tenta desenhar no canvas
- **THEN** nenhuma célula da camada travada é alterada

### Requirement: Canvas integrado às ferramentas geométricas e desfazer/refazer
O sistema MUST permitir desenhar no canvas usando as ferramentas de `core/drawing_tools.py` (lápis, borracha, balde, retângulo, círculo, triângulo por 3 cliques e polígono livre com pré-visualização) e suportar desfazer e refazer.

#### Scenario: Desenho com pré-visualização e desfazer/refazer
- **WHEN** o usuário clica com uma ferramenta ativa no canvas e aciona desfazer
- **THEN** as células alteradas pela operação são revertidas ao estado anterior e restauradas ao acionar refazer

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

### Requirement: Modo de teste rápido em subprocesso isolado
O sistema MUST permitir acionar o teste rápido no `editor/`, salvando o mapa e as variáveis atuais em JSON UTF-8 e iniciando `runtime/` em subprocesso isolado.

#### Scenario: Disparo do teste rápido a partir do editor
- **WHEN** o usuário aciona a ação **Teste Rápido** na barra de ferramentas
- **THEN** o mapa e as variáveis atuais são salvos em JSON UTF-8 e o runtime é iniciado em subprocesso isolado apontando para os arquivos salvos
