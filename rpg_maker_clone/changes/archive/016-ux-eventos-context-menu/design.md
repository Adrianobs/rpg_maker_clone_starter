# Design: 016-ux-eventos-context-menu

## Decisões de Arquitetura

### 1. Criação explícita de eventos no canvas
- No modo de edição de eventos (`modo_eventos == True`):
  - **Clique simples (botão esquerdo)** em célula **vazia**: não cria evento; limpa a seleção atual de evento, emite/notifica desseleção e oculta o `EventInspector`.
  - **Clique simples (botão esquerdo)** em célula **com evento**: seleciona o evento existente e exibe/carrega seus dados no `EventInspector`.
  - **Duplo clique (botão esquerdo, `mouseDoubleClickEvent`)** em célula **vazia**: cria um novo evento com ID único naquela coordenada, seleciona-o e exibe o `EventInspector`.
  - **Botão direito em célula vazia → "Novo Evento"**: executa a mesma lógica de criação explícita de evento na célula clicada.

### 2. Clipboard interno do editor para eventos
- O editor mantém um atributo em memória (ex.: `_event_clipboard: dict | None`) contendo uma **cópia profunda** (`copy.deepcopy`) do evento copiado.
- **Copiar:** grava `copy.deepcopy(evento)` em `_event_clipboard`.
- **Colar (em célula vazia `(x, y)`):** gera um novo ID único (sem colidir com nenhum evento existente no mapa ativo), cria uma cópia profunda de `_event_clipboard`, atualiza `posicao` para `[x, y]`, adiciona o evento à lista `eventos` do mapa ativo, seleciona o novo evento e exibe o `EventInspector`.
- A ação **"Colar"** no menu de contexto de célula vazia fica **desabilitada** (`setEnabled(False)`) quando `_event_clipboard` for `None`.

### 3. Regra de Duplicação de Evento
- Ao acionar **"Duplicar"** sobre um evento existente na posição `(x, y)`:
  - Gera uma cópia profunda do evento com um novo **ID único**.
  - **Posicionamento:** busca a primeira célula adjacente livre dentro dos limites do mapa na seguinte ordem de prioridade:
    1. `(x + 1, y)` (direita)
    2. `(x, y + 1)` (abaixo)
    3. `(x - 1, y)` (esquerda)
    4. `(x, y - 1)` (acima)
  - Se nenhuma das 4 adjacentes estiver livre dentro dos limites do mapa, busca a primeira célula vazia disponível no mapa (varredura simples `y`, `x`).
  - Se o mapa estiver completamente cheio (sem célula livre), não cria duplicata e mantém o estado consistente (sem erro não tratado).
  - Ao criar a duplicata, seleciona o novo evento e exibe o `EventInspector`.

### 4. Deleção de evento por tecla `Delete` e menu de contexto
- **Tecla `Delete`:**
  - Capturada quando o modo de eventos está ativo, há um evento selecionado e o foco **não** está em um campo de texto editável do inspetor (`QLineEdit`, `QTextEdit`, `QPlainTextEdit`, `QSpinBox`, etc.).
  - Remove o evento da lista `eventos` do mapa ativo.
  - Limpa a seleção atual e oculta o `EventInspector`.
- **Menu de contexto → "Deletar":**
  - Executa a mesma rotina de remoção do evento clicado, limpando a seleção e ocultando o `EventInspector`.

### 5. Menus de Contexto no Canvas (Modo Eventos)
- No modo de eventos, o clique com o botão direito **não** aciona o conta-gotas (eyedropper) de tiles. Em vez disso, exibe um `QMenu` contextual conforme o conteúdo da célula clicada:
  - **Célula com evento existente:**
    - `Editar`: seleciona o evento, garante o `EventInspector` visível e dá foco ao inspetor.
    - `Copiar`: salva cópia profunda no clipboard interno.
    - `Duplicar`: cria cópia com novo ID único em célula adjacente livre (conforme seção 3).
    - `Deletar`: remove o evento, limpa a seleção e oculta o `EventInspector`.
  - **Célula vazia:**
    - `Novo Evento`: cria um novo evento na célula clicada, seleciona-o e exibe o `EventInspector`.
    - `Colar`: habilitada somente se `_event_clipboard` não for `None`; cola o evento copiado na célula clicada com novo ID único.

### 6. Sincronização de Estado
- Toda operação de criação, duplicação, colagem ou deleção de evento atualiza `map_data["eventos"]` do mapa ativo e mantém `canvas`, `minimap` e `event_inspector` sincronizados na mesma referência do mapa.

## Arquivos a Tocar
- `editor/canvas.py`:
  - Ajustar `mousePressEvent` no modo eventos para que clique simples em célula vazia apenas limpe a seleção (sem criar evento).
  - Implementar `mouseDoubleClickEvent` para criação explícita de evento em célula vazia.
  - Interceptar clique direito no modo eventos (evitando conta-gotas) para abrir o `QMenu` contextual de evento existente ou célula vazia (ou emitir sinal para `EditorMainWindow`).
  - Tratar `keyPressEvent` para tecla `Delete` quando houver evento selecionado e foco estiver no canvas.
- `editor/main_window.py`:
  - Gerenciar clipboard interno de eventos (`copy.deepcopy`) e geração de ID único.
  - Implementar ações/métodos públicos ou handlers para `Novo Evento`, `Editar`, `Copiar`, `Colar`, `Duplicar` e `Deletar` conectados ao menu de contexto do canvas.
  - Garantir que `Delete` no nível da janela principal só delete evento quando o foco não estiver em widgets de entrada de texto do inspetor.
  - Garantir limpeza de seleção, ocultamento do `EventInspector` e atualização visual do canvas/minimapa após deleção ou clique simples em célula vazia.
- `tests/ui/test_event_context_menu.py` (novo arquivo):
  - Testes reais de UI via `pytest-qt` abrindo `EditorMainWindow()`.
