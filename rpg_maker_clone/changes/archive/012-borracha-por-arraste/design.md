# Design: 012-borracha-por-arraste

## Visão Geral da Solução
A mudança reutiliza os padrões já estabelecidos no canvas do editor para:
- **Traço contínuo do pincel** (agrupamento de múltiplas células em um único comando/lote de undo/redo, ignorando células já visitadas no mesmo traço).
- **Pré-visualização dinâmica de retângulo** (exibindo contorno/preview sobre o canvas durante o arraste antes de confirmar a operação ao soltar o botão esquerdo).

## Arquivos Exatos a Tocar
- `editor/` (canvas de edição e janela principal onde o estado da ferramenta, camada e modos é gerenciado — ex.: `editor/canvas.py` e/ou `editor/main_window.py`, conforme estrutura real encontrada na implementação).
- `tests/ui/` (novo ou existente arquivo de testes `pytest-qt` para ferramentas do canvas, ex.: `tests/ui/test_eraser_drag.py`).

## Arquitetura e Fronteiras
- Nenhuma importação proibida: toda a lógica de mouse, modificador `Shift`, preview visual e limpeza de estado permanece em `editor/`.
- A camada `core/` permanece sem dependências de UI; operações de undo/redo reutilizam o histórico existente em `core/`.
- `runtime/` e `schemas/` não são alterados.

## Detalhamento Técnico

### 1. Borracha contínua por arraste
- Ao pressionar o botão esquerdo do mouse com a ferramenta borracha ativa (sem `Shift`):
  - Verificar `_layer_is_locked()`. Se a camada estiver travada, não iniciar o traço e não registrar nada no histórico.
  - Iniciar estado de arraste da borracha (ex.: flag de arraste ativo e conjunto `set` de células já processadas no traço atual).
  - Apagar imediatamente a célula inicial (definir como `-1` na camada ativa, ou `0` se no modo de colisão caso aplicável) e registrar a alteração para o lote de undo/redo.
- Durante o movimento do mouse (`mouseMoveEvent`) com arraste da borracha ativo:
  - Converter posição para `(cx, cy)`. Se estiver fora dos limites do mapa ou já presente no conjunto de células visitadas do traço, ignorar.
  - Adicionar `(cx, cy)` ao conjunto de visitadas e acumular/aplicar a remoção na camada ativa.
- Ao soltar o botão esquerdo (`mouseReleaseEvent`):
  - Finalizar o traço e consolidar todas as células efetivamente alteradas em **uma única operação** no histórico de undo/redo.
  - Se nenhuma célula foi alterada (ex.: todas já estavam vazias), não poluir o histórico com uma operação vazia.
  - Limpar o estado de arraste.

### 2. Apagar em retângulo com Shift
- Ao pressionar o botão esquerdo do mouse com a ferramenta borracha ativa **e** modificador `Shift` pressionado:
  - Verificar `_layer_is_locked()`. Se a camada estiver travada, não iniciar a seleção e não registrar nada no histórico.
  - Registrar a célula inicial `(start_x, start_y)` e ativar o modo de preview retangular da borracha, sem alterar ainda a camada ativa.
- Durante o movimento do mouse:
  - Atualizar a célula atual `(end_x, end_y)` e disparar `update()` no canvas para redesenhar o contorno/preview dinâmico do retângulo (usando o mesmo estilo visual de preview das ferramentas geométricas).
- Ao soltar o botão esquerdo:
  - Calcular todas as células `(x, y)` dentro do retângulo inclusivo `[min(start_x, end_x), max(start_x, end_x)] x [min(start_y, end_y), max(start_y, end_y)]` respeitando os limites do mapa.
  - Apagar todas as células alteradas da camada ativa em **uma única operação** no histórico de undo/redo.
  - Limpar o estado de seleção/preview retangular e atualizar o canvas.

### 3. Limpeza de estado
- Criar ou reutilizar um método de limpeza de estado de interação (ex.: `_clear_eraser_state()` / reset de preview) chamado ao:
  - Trocar de ferramenta ativa;
  - Trocar de camada ativa;
  - Entrar em modo de edição de eventos;
  - Entrar em modo de edição de colisão.

### 4. Estratégia de Testes (`tests/ui/`)
Usar `pytest-qt` (`qtbot`) para simular eventos reais de mouse e teclado no widget do editor/canvas:
1. **Arraste contínuo + undo/redo único:** preencher múltiplas células, pressionar e arrastar a borracha sobre elas, soltar, confirmar que foram apagadas, executar `undo` uma vez e confirmar restauração completa, executar `redo` uma vez e confirmar remoção novamente.
2. **Camada travada:** travar a camada ativa, pressionar e arrastar a borracha sobre células preenchidas, confirmar que nenhum tile foi alterado e o histórico não recebeu operação.
3. **Shift + arraste retangular + preview + undo/redo único:** preencher uma região retangular, segurar `Shift`, pressionar no canto inicial, mover até o canto oposto e verificar que o estado de preview retangular está ativo sem ter alterado os tiles ainda; soltar o botão e verificar que toda a região foi apagada; executar `undo` uma vez e confirmar restauração total, e `redo` uma vez para confirmar limpeza novamente.
