# Proposal: 009-editar-eventos

## Objetivo
Permitir selecionar, reabrir e editar propriedades, páginas condicionais e comandos de eventos já existentes no mapa dentro do modo de edição de eventos do editor, atualizando o registro original na lista `eventos` sem criar duplicatas na mesma coordenada.

## Escopo
- **Entra nesta mudança:**
  - Seleção de um evento existente ao clicar em sua célula no canvas com o modo de edição de eventos ativo.
  - Carregamento automático dos dados atuais do evento selecionado (propriedades visuais/sprite, posição, direção, rota de movimento manual, páginas condicionais e comandos no-code em JSON) no inspetor/editor.
  - Edição e salvamento das alterações diretamente no objeto do evento existente na lista `eventos` do mapa, sem duplicar entradas na mesma posição.
  - Manutenção da compatibilidade total com o formato de evento já utilizado em `core/`, `runtime/` e `schemas/map.schema.json`.
  - Testes automatizados de UI com `pytest-qt` em `tests/ui/` validando seleção, edição de propriedades/páginas/comandos, salvamento e ausência de duplicatas.
- **Fica explicitamente fora:**
  - Alterações em `core/` ou `runtime/` (a menos que estritamente necessárias para compatibilidade de contrato).
  - Alterações em `schemas/map.schema.json`.
  - Camada de colisão dedicada (`010-camada-de-colisao-e-profundidade`).
  - Zoom, pan, conta-gotas ou atalhos globais do canvas (`011-qualidade-de-vida-editor`).
  - Exclusão em lote ou copiar/colar eventos entre células.

## Critérios de Aceite (WHEN/THEN)
- **WHEN** o usuário ativa o modo de edição de eventos e clica em uma célula que já possui um evento **THEN** o evento existente é selecionado e seus dados atuais (sprite, posição, direção, rota de movimento, páginas condicionais e comandos) são carregados no inspetor/editor sem alterar os tiles das camadas.
- **WHEN** o usuário modifica propriedades visuais, direção, rota de movimento, páginas condicionais ou comandos de um evento selecionado e salva as alterações **THEN** o evento correspondente na lista `eventos` do mapa é atualizado in-place com os novos valores, sem criar um segundo evento na mesma célula.
- **WHEN** o usuário reabre o mesmo evento após salvar as alterações **THEN** o inspetor exibe os valores atualizados anteriormente.
- **WHEN** o usuário clica em uma célula vazia no modo de edição de eventos **THEN** o fluxo existente de criação/seleção de novo evento continua funcionando normalmente.
