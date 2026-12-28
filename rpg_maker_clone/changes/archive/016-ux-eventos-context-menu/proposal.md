# Proposta: 016-ux-eventos-context-menu

## Contexto e Problema
Atualmente, no modo de edição de eventos do editor (`editor_interface`), um clique simples em qualquer célula vazia cria imediatamente um novo evento. Esse comportamento causa criação acidental de eventos ao navegar ou ao tentar apenas desselecionar o evento atual para ocultar o inspetor.

Além disso, não há atalho de teclado (`Delete`) nem menu de contexto no canvas para gerenciar eventos (criar, editar, copiar, colar, duplicar e deletar), o que torna o fluxo de criação e organização de eventos mais lento e menos intuitivo para o usuário.

## Objetivo
Tornar a manipulação de eventos no canvas explícita, segura e produtiva:
1. **Criação explícita de eventos:** Clique simples em célula vazia apenas limpa a seleção atual e oculta o inspetor de eventos. A criação ocorre apenas por **duplo clique** em célula vazia ou pelo menu de contexto (**botão direito → Novo Evento**).
2. **Deleção por tecla e menu de contexto:** Permitir deletar o evento selecionado via tecla `Delete` (sem interferir em campos de texto do inspetor) ou via menu de contexto (**botão direito → Deletar**), limpando a seleção e ocultando o inspetor.
3. **Menu de contexto em evento existente:** Exibir as ações **Editar**, **Copiar**, **Duplicar** e **Deletar** ao clicar com o botão direito sobre um evento no modo de eventos.
4. **Menu de contexto em célula vazia:** Exibir as ações **Novo Evento** e **Colar** (habilitada apenas quando houver um evento copiado no clipboard interno do editor) ao clicar com o botão direito em uma célula vazia no modo de eventos.

## Escopo
- **Inclui:**
  - Alteração de `editor/canvas.py` e `editor/main_window.py` (e, se aplicável, integração com `editor/event_inspector.py`) para duplo clique, tecla `Delete`, clipboard interno de evento e menus de contexto no modo eventos.
  - Testes reais de UI em `tests/ui/` usando `pytest-qt` e `EditorMainWindow()`.
  - Atualização da spec viva `specs/capacidades/editor_interface/spec.md` após implementação.
- **Não inclui:**
  - Alterações no formato JSON de eventos em `schemas/` ou `core/`.
  - Alterações no motor de execução em `runtime/`.
  - Persistência de clipboard entre sessões do editor (o clipboard é interno em memória).
