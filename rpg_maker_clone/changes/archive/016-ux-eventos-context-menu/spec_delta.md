# Spec Delta: 016-ux-eventos-context-menu

Capacidade afetada: `specs/capacidades/editor_interface/spec.md`

## MODIFIED Requirements

### Requirement: Modo de edição de eventos sobreposto ao mapa
O sistema MUST permitir alternar para um modo de edição de eventos sobreposto às camadas do mapa no editor, selecionando eventos existentes com clique simples sem alterar os tiles das camadas. Um clique simples em célula vazia MUST apenas limpar a seleção atual e ocultar o `EventInspector`, sem criar evento. Um novo evento MUST ser criado apenas por **duplo clique** em célula vazia ou pelo menu de contexto (**botão direito → Novo Evento**).

#### Scenario: Clique simples em célula vazia não cria evento
- **WHEN** o usuário ativa o modo de eventos e faz um clique simples com o botão esquerdo em uma célula vazia do canvas
- **THEN** nenhum novo evento é criado, a seleção atual é limpa e o `EventInspector` é ocultado

#### Scenario: Criação de evento por duplo clique em célula vazia
- **WHEN** o usuário ativa o modo de eventos e dá um duplo clique com o botão esquerdo em uma célula vazia do canvas
- **THEN** um novo evento com ID único é criado naquela coordenada, selecionado e o `EventInspector` torna-se visível com seus dados carregados

#### Scenario: Seleção e reabertura de evento existente
- **WHEN** o usuário ativa o modo de eventos e clica com o botão esquerdo em uma célula que já possui um evento
- **THEN** o evento existente é selecionado (sem criar duplicata) e seus dados atuais são carregados no `EventInspector`

## ADDED Requirements

### Requirement: Deleção de evento por tecla Delete e menu de contexto
O sistema MUST permitir deletar o evento selecionado no modo de eventos pressionando a tecla `Delete` (quando o foco estiver no canvas/janela principal e não em um campo de texto editável do inspetor) ou selecionando **Deletar** no menu de contexto do evento.

#### Scenario: Deleção via tecla Delete
- **WHEN** o usuário está no modo de eventos com um evento selecionado, o foco não está em um campo de texto do inspetor e pressiona `Delete`
- **THEN** o evento é removido de `map_data["eventos"]`, a seleção é limpa e o `EventInspector` é ocultado

#### Scenario: Tecla Delete não interfere em campos de texto do inspetor
- **WHEN** o usuário está editando texto dentro de um campo do `EventInspector` e pressiona `Delete`
- **THEN** o evento selecionado não é removido

#### Scenario: Deleção via menu de contexto
- **WHEN** o usuário clica com o botão direito sobre um evento existente no modo de eventos e escolhe **Deletar**
- **THEN** o evento é removido de `map_data["eventos"]`, a seleção é limpa e o `EventInspector` é ocultado

### Requirement: Menu de contexto em evento existente
O sistema MUST exibir um menu de contexto ao clicar com o botão direito sobre um evento existente no modo de eventos contendo as opções **Editar**, **Copiar**, **Duplicar** e **Deletar**, sem acionar o conta-gotas de tiles.

#### Scenario: Editar evento pelo menu de contexto
- **WHEN** o usuário clica com o botão direito sobre um evento existente e escolhe **Editar**
- **THEN** o evento é selecionado e o `EventInspector` permanece visível e focado com seus dados carregados

#### Scenario: Copiar evento pelo menu de contexto
- **WHEN** o usuário clica com o botão direito sobre um evento existente e escolhe **Copiar**
- **THEN** uma cópia profunda do evento é armazenada no clipboard interno do editor

#### Scenario: Duplicar evento pelo menu de contexto
- **WHEN** o usuário clica com o botão direito sobre um evento existente e escolhe **Duplicar**
- **THEN** uma cópia profunda do evento é criada com um novo ID único na primeira célula adjacente livre (direita, abaixo, esquerda, acima; ou primeira célula livre do mapa se todas adjacentes estiverem ocupadas), e o novo evento é selecionado no `EventInspector`

### Requirement: Menu de contexto em célula vazia no modo de eventos
O sistema MUST exibir um menu de contexto ao clicar com o botão direito em uma célula vazia no modo de eventos contendo as opções **Novo Evento** e **Colar** (habilitada apenas quando houver um evento copiado no clipboard interno), sem acionar o conta-gotas de tiles.

#### Scenario: Novo Evento pelo menu de contexto em célula vazia
- **WHEN** o usuário clica com o botão direito em uma célula vazia no modo de eventos e escolhe **Novo Evento**
- **THEN** um novo evento com ID único é criado na posição clicada, selecionado e exibido no `EventInspector`

#### Scenario: Colar evento desabilitado com clipboard vazio
- **WHEN** não há evento copiado no clipboard interno e o usuário abre o menu de contexto em uma célula vazia
- **THEN** a ação **Colar** está desabilitada

#### Scenario: Colar evento em célula vazia com novo ID único
- **WHEN** existe um evento copiado no clipboard interno e o usuário clica com o botão direito em uma célula vazia e escolhe **Colar**
- **THEN** uma cópia profunda do evento copiado é criada na posição clicada com um novo ID único, selecionada e exibida no `EventInspector`
