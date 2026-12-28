# Spec Delta: 014-redesign-interface-barra-unica

Capacidade afetada: `specs/capacidades/editor_interface/spec.md`

## MODIFIED Requirements

### Requirement: Janela principal redimensionável para monitores wide e ultrawide
O sistema MUST exibir uma janela principal em `PySide6` usando `QSplitter` horizontal com **barra lateral esquerda única** (consolidando Paleta de Tileset, espaço/placeholder para Árvore de Mapas, `LayerPanel`, `MinimapWidget` e `EventInspector`) e canvas central à direita, **sem barra lateral direita**. A barra lateral esquerda MUST usar `QSplitter` vertical e seções colapsáveis que permitam redimensionar alturas e minimizar/expandir cada painel individualmente.

#### Scenario: Redimensionamento de divisores e ausência de barra lateral direita
- **WHEN** o usuário abre o `EditorMainWindow` e redimensiona o `QSplitter` horizontal entre a barra lateral esquerda e o canvas central
- **THEN** não existe barra lateral direita e as larguras da barra esquerda e do canvas são atualizadas sem colapsar ou quebrar o layout da janela

#### Scenario: Minimizar e expandir seções da barra lateral esquerda
- **WHEN** o usuário clica no cabeçalho colapsável de uma seção da barra lateral esquerda (Paleta de Tileset, Árvore de Mapas, Camadas, Minimapa ou Inspetor)
- **THEN** o conteúdo dessa seção é ocultado ao minimizar e exibido novamente ao expandir, sem afetar o estado das demais seções

### Requirement: Inspetor visual de evento e editor no-code de páginas
O sistema MUST oferecer um inspetor visual com sprite, posição inicial (restrita aos limites do mapa e protegida contra sobrescrita de célula já ocupada por outro evento), direção, rota de movimento manual, páginas condicionais e construtor visual de comandos no-code em JSON, **permanecendo oculto contextualmente enquanto nenhum evento estiver selecionado** e sincronizando edições pendentes antes de salvar ou iniciar o teste rápido.

#### Scenario: Ocultamento automático ao desselecionar ou trocar de camada
- **WHEN** o usuário possui um evento selecionado (com o `EventInspector` visível) e clica em um tile vazio ou troca de camada/sai do modo de eventos
- **THEN** o `EventInspector` é ocultado automaticamente

#### Scenario: Exibição contextual ao selecionar evento
- **WHEN** o usuário seleciona um evento existente ou cria um evento no modo de eventos
- **THEN** o `EventInspector` torna-se visível com os dados do evento selecionado carregados

## ADDED Requirements

### Requirement: Barra de ferramentas superior com ícones e tooltips
O sistema MUST exibir na barra de ferramentas superior (`QToolBar`) ícones limpos (`QIcon` gerados programaticamente via `QPainter` ou `QStyle`, sem depender de arquivos externos faltantes) e tooltips descritivos para as ferramentas de edição (pincel, borracha, balde, retângulo, círculo, triângulo, polígono, seleção) e ações de histórico (desfazer/refazer), substituindo botões de texto longo.

#### Scenario: Ferramentas com ícones e tooltips válidos na toolbar
- **WHEN** o usuário abre o `EditorMainWindow` e inspeciona a barra de ferramentas superior
- **THEN** cada ferramenta de edição e ação de desfazer/refazer possui `QIcon` não nulo e tooltip descritivo não vazio
