# Spec Delta 003

## ADDED Requirements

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
