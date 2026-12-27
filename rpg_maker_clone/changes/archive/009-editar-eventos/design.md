# Design: 009-editar-eventos

## Arquivos a Criar / Alterar
> Nota: os caminhos exatos de módulos internos em `editor/` devem ser confirmados pelo agente implementador antes de editar, respeitando `docs/ARCHITECTURE.md`.

- `editor/` — componentes de canvas/sobreposição de eventos, janela principal e inspetor visual de evento/editor no-code de páginas:
  - Ao clicar em uma célula no modo de edição de eventos, localizar primeiro se já existe um evento naquela coordenada `(x, y)` na lista `eventos` do mapa ativo.
  - Caso exista, selecionar o evento existente e popular os campos do inspetor (propriedades visuais/sprite, posição, direção, rota de movimento manual, páginas condicionais e lista de comandos JSON no-code).
  - Ao confirmar/salvar as alterações no inspetor, atualizar o item correspondente na lista `eventos` do mapa (substituindo ou atualizando pelo índice/referência do evento selecionado), garantindo que não seja criada uma duplicata na mesma posição.
- `tests/ui/` — novo arquivo de teste ou expansão da suíte de testes de eventos com `pytest-qt`:
  - Simular clique em célula com evento existente no modo de eventos.
  - Verificar carregamento correto dos dados atuais no inspetor.
  - Modificar propriedades, páginas condicionais e comandos, salvar e verificar que `mapa["eventos"]` contém o evento atualizado e mantém a mesma contagem (sem duplicata).

## Contratos e Schemas
- `schemas/map.schema.json`: **nenhuma alteração necessária** (`eventos` permanece um array de objetos compatível com o formato já consumido por `core/` e `runtime/`).
- Fronteiras de camada:
  - `core/`: não deve ser alterado nesta mudança (mantém lógica pura sem dependência de UI).
  - `runtime/`: não deve ser alterado nesta mudança (consome o mesmo formato JSON de `eventos`).
  - `editor/`: concentra a seleção, carregamento no inspetor e atualização in-place na lista `eventos` do mapa.

## Riscos e Regressão
- **Duplicação de eventos na mesma célula:** salvar alterações via lógica de "adicionar novo evento" em vez de atualizar o índice/evento selecionado geraria duplicatas; o salvamento deve verificar explicitamente se está em modo de edição de um evento existente.
- **Sincronização do inspetor:** ao alternar de um evento para outro ou para uma célula vazia, os campos de páginas condicionais e comandos devem ser limpos/repopulados corretamente para evitar vazamento de estado entre eventos.
- **Compatibilidade UTF-8 e serialização JSON:** strings com acentos em nomes, diálogos ou comandos no-code devem permanecer íntegras ao salvar e recarregar o mapa.
- **Regressão na criação de eventos:** clicar em uma célula sem evento deve continuar permitindo criar um novo evento normalmente.
