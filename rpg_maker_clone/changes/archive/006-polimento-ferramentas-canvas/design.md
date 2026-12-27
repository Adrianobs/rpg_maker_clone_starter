# Design: 006-polimento-ferramentas-canvas

## Arquivos a Criar / Alterar
- `editor/canvas_widget.py` — Gerenciar estado de arraste contínuo do pincel/lápis (acumulando células modificadas entre `mousePressEvent`, `mouseMoveEvent` e `mouseReleaseEvent` para gravar um único lote no histórico de undo/redo) e exibir/atualizar a pré-visualização dinâmica de retângulo e círculo no `paintEvent` durante o arraste.
- `core/history.py` — *(somente se necessário, após leitura pelo implementador)* garantir suporte a registro de lote de alterações (`UndoRedoStack` / operação agrupada) para um traço contínuo do pincel; se a API atual já aceitar um único comando/lote, nenhuma alteração será necessária em `core/`.
- `core/drawing_tools.py` — *(somente se necessário, após leitura pelo implementador)* reutilizar as funções existentes de cálculo de células de retângulo e círculo tanto para o preview quanto para a aplicação final, sem duplicar geometria no `editor/`.
- `tests/ui/test_editor_canvas_tools.py` *(ou arquivo de teste de canvas existente em `tests/ui/`)* — Adicionar testes com `pytest-qt` simulando `mousePress`, `mouseMove` e `mouseRelease` para:
  - pincel por arraste em múltiplas células + undo/redo em operação única;
  - pincel por arraste em camada travada sem alteração;
  - preview dinâmico de retângulo e círculo durante o arraste e confirmação ao soltar.

> **Nota do Planejador:** Como `agents/planejador.yaml` restringe a leitura direta de `core/`, `runtime/` e `editor/`, o agente implementador deve confirmar os nomes exatos das classes, métodos e arquivos em `editor/` e `tests/ui/` antes de editar.

## Contratos e Schemas
- **Schemas afetados:** Nenhum arquivo em `schemas/` é alterado.
- **Fronteiras de camada impactadas:**
  - `editor/`: captura de eventos de mouse (`press`/`move`/`release`), renderização do preview visual (seguindo o padrão já usado em triângulo e polígono) e consolidação do traço de pincel no histórico.
  - `core/`: permanece livre de `PySide6` e `pygame`; reutiliza apenas a lógica geométrica e de histórico já existente.
  - `runtime/`: não impactado.

## Fluxo Técnico Esperado
1. **Pincel por arraste:**
   - No `mousePressEvent` (botão esquerdo, camada não travada): iniciar o estado de traço, registrar o estado anterior (ou buffer de células alteradas `{ (x, y): valor_antigo }`) e pintar a célula inicial imediatamente para feedback visual.
   - No `mouseMoveEvent` (enquanto botão esquerdo estiver pressionado e traço ativo): se o cursor entrar em uma nova célula válida ainda não processada no traço atual, registrar seu valor anterior (se ainda não registrado) e aplicar o tile selecionado.
   - No `mouseReleaseEvent`: finalizar o traço e empilhar **uma única** entrada no histórico de desfazer/refazer contendo todas as células efetivamente alteradas no arraste (evitando empilhar operação vazia se nada mudou).
2. **Pré-visualização de retângulo e círculo:**
   - No `mousePressEvent` (ferramenta retângulo ou círculo, botão esquerdo, camada não travada): armazenar célula inicial `(x0, y0)` e célula atual `(x1, y1)` sem modificar a camada.
   - No `mouseMoveEvent`: atualizar `(x1, y1)` e solicitar `update()` para redesenhar o contorno/preview dinâmico usando o mesmo estilo visual já empregado por triângulo e polígono.
   - No `mouseReleaseEvent`: aplicar a forma final na camada ativa em uma única operação de undo/redo, limpar o estado de preview e chamar `update()`.

## Riscos e Regressão
- **Desempenho no arraste:** Evitar redesenhar/empilhar histórico para movimentos repetidos dentro da mesma célula `(x, y)`.
- **Consistência de undo/redo:** Se o usuário passar duas vezes pela mesma célula durante um único arraste de pincel, o valor original anterior ao traço não deve ser sobrescrito pelo novo valor.
- **Estado travado / troca de ferramenta:** Limpar qualquer traço ou preview pendente se a ferramenta mudar ou a camada ativa ficar travada, evitando estado órfão no canvas.
- **Compatibilidade com fluxos existentes:** Manter o comportamento atual de clique simples no pincel, borracha, balde, triângulo por 3 cliques e polígono livre.
