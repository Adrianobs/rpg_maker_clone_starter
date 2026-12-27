# Spec Delta: 009-editar-eventos

Capacidade afetada: `specs/capacidades/editor_interface/spec.md`

## MODIFIED Requirements

### Requirement: Modo de edição de eventos sobreposto ao mapa
O sistema MUST permitir alternar para um modo de edição de eventos sobreposto às camadas do mapa no editor, selecionando eventos existentes para edição ou criando novos eventos em células vazias sem alterar os tiles das camadas.

#### Scenario: Criação e seleção de evento na célula
- **WHEN** o usuário ativa o modo de eventos e clica em uma célula vazia do canvas
- **THEN** um evento é criado e selecionado naquela coordenada sem alterar os tiles das camadas

#### Scenario: Seleção e reabertura de evento existente
- **WHEN** o usuário ativa o modo de eventos e clica em uma célula que já possui um evento
- **THEN** o evento existente é selecionado (sem criar duplicata) e seus dados atuais (sprite, posição, direção, rota de movimento, páginas condicionais e comandos) são carregados no inspetor

### Requirement: Inspetor visual de evento e editor no-code de páginas
O sistema MUST oferecer um inspetor visual com sprite, posição inicial, direção, rota de movimento manual, páginas condicionais e construtor visual de comandos no-code em JSON, permitindo tanto configurar novos eventos quanto editar e salvar alterações em eventos existentes.

#### Scenario: Edição de comando no-code em JSON
- **WHEN** o usuário adiciona um comando visual de alteração de variável em uma página do evento
- **THEN** a lista de comandos JSON da página contém o comando estruturado sem código textual livre

#### Scenario: Salvar alterações em evento existente sem duplicar
- **WHEN** o usuário edita propriedades, páginas condicionais ou comandos de um evento selecionado no inspetor e confirma o salvamento
- **THEN** o evento existente na lista `eventos` do mapa é atualizado in-place com os novos valores, a quantidade total de eventos na mesma posição permanece 1 e o formato permanece compatível com `core/` e `runtime/`
