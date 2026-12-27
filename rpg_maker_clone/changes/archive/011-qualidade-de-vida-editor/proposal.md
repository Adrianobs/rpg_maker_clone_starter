# Proposal: 011-qualidade-de-vida-editor

## Motivação
O editor já possui as ferramentas básicas de desenho (pincel por arraste, borracha, balde, retângulo, círculo, triângulo, polígono), 5 camadas, tileset PNG, edição de eventos e camada de colisão. Porém, fluxos diários de construção de mapas ainda exigem ações repetitivas e oferecem pouca ergonomia visual.

Esta mudança adiciona um conjunto de recursos de qualidade de vida (QoL) no editor e lógica pura auxiliar em `core/`, elevando a produtividade na criação de mapas sem quebrar a arquitetura nem os formatos JSON existentes.

## Objetivo
Implementar na interface do editor (`editor/`) e na camada de lógica pura (`core/`):
1. **Conta-gotas (Eyedropper):** botão direito ou `Alt + clique` copia o tile da camada ativa (ou primeira camada visível não vazia) para o pincel/paleta.
2. **Zoom e Pan no Canvas:** zoom com `Ctrl + roda do mouse` (com limites seguros de escala) e pan arrastando com botão do meio do mouse ou `Espaço + arraste`.
3. **Grade e atalhos de teclado:** `G` (alternar grade), `B` (pincel), `E` (borracha), `F` (balde), `Ctrl+Z` / `Ctrl+Y` (desfazer/refazer).
4. **Minimapa / Visão geral:** painel/miniatura exibindo o mapa inteiro com retângulo indicando a área visível atual.
5. **Copiar e colar região:** seleção retangular em múltiplas camadas para copiar estruturas prontas e carimbar/colar em outro local como uma única operação no histórico de undo/redo.
6. **Autotile simples (bordas automáticas):** modo opcional que calcula automaticamente o tile de borda/canto via bitmask de vizinhos (grama, água ou estrada), com lógica pura isolada em `core/`.
7. **Testes:** unitários em `tests/unit/` e de UI com `pytest-qt` em `tests/ui/`.

## Escopo e Restrições
- Não altera schemas JSON obrigatórios de mapa, tileset ou variáveis.
- `core/` continua sem importar `PySide6` ou `pygame`.
- Todas as operações de edição em lote (como colar região e aplicar autotile) respeitam camadas travadas e são agrupadas no histórico de undo/redo existente.
- Não faz parte desta mudança: borracha por arraste / apagar em retângulo com `Shift` (reservado para `012-borracha-por-arraste`).
