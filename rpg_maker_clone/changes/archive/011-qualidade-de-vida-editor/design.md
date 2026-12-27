# Design: 011-qualidade-de-vida-editor

## Visão Geral da Arquitetura
Seguindo `docs/ARCHITECTURE.md`:
- **`core/`** recebe apenas funções puras (sem PySide6/pygame):
  - Cálculo de bitmask de autotile (4 vizinhos ortogonais ou 8 vizinhos) e seleção de índice de tile conforme tabela de mapeamento configurável para grama, água ou estrada.
  - Recorte (`copy_region`) e carimbo (`paste_region`) retangular em múltiplas camadas, retornando a lista de alterações (`changes`) para integração direta com o histórico de undo/redo existente.
- **`editor/`** integra as interações de mouse, teclado, visualização e painéis:
  - Conta-gotas no canvas e sincronização com a paleta de tileset.
  - Zoom (`Ctrl + roda do mouse`) e Pan (botão do meio ou `Espaço + arraste`) com limites seguros de escala (ex.: `0.5` a `4.0`).
  - Toggle de grade (`G`) e atalhos (`B`, `E`, `F`, `Ctrl+Z`, `Ctrl+Y`).
  - Widget de minimapa exibindo a prévia do mapa inteiro e o retângulo da viewport atual.
  - Ferramenta/modo de seleção retangular para copiar e colar estruturas em múltiplas camadas como operação única de undo/redo.
  - Toggle opcional de autotile ao pintar grama, água ou estrada.

## Arquivos Exatos a Tocar

### `core/`
- `core/autotile.py` (novo): funções puras para cálculo de bitmask de vizinhos (N/L/S/O e/ou diagonais), mapeamento para variações de borda/canto e atualização de células vizinhas afetadas.
- `core/drawing_tools.py` (modificado): funções puras de recorte retangular (`copy_region`) e carimbo/colagem em múltiplas camadas (`paste_region`) com suporte a lista de deltas para histórico de undo/redo.

### `editor/`
- `editor/canvas.py` (modificado):
  - Conta-gotas com botão direito ou `Alt + clique` (emite sinal com `tile_id` copiado).
  - Zoom com `Ctrl + roda do mouse` (limites seguros de escala) e pan com botão do meio ou `Espaço + arraste`.
  - Estado `show_grid` e renderização opcional da grade de tiles.
  - Modo de seleção retangular (preview durante arraste) para copiar região e preview/carimbo para colar região em múltiplas camadas.
  - Integração opcional do modo autotile ao aplicar pincel.
  - Sinal de atualização de viewport (`viewport_changed`) para sincronizar o minimapa.
- `editor/minimap.py` (novo): widget `QWidget` exibindo miniatura do mapa completo e retângulo indicando a área visível atual do canvas.
- `editor/main_window.py` (modificado):
  - Conectar sinal do conta-gotas do canvas à seleção da paleta.
  - Atalhos de teclado (`G`, `B`, `E`, `F`, `Ctrl+Z`, `Ctrl+Y`).
  - Acoplar o widget `MinimapWidget` em painel lateral/dock sem quebrar o `QSplitter`.
  - Controles de UI (botões/ações) para copiar/colar região e ativar/desativar modo autotile.
- `editor/palette.py` (modificado, se necessário): método auxiliar para selecionar programaticamente um `tile_id` quando o conta-gotas for acionado.

### `runtime/`
- Nenhum arquivo em `runtime/` será modificado.

### `tests/`
- `tests/unit/test_autotile.py` (novo): testes de bitmask para tiles isolados, bordas, cantos, centro cercado e tipos suportados (grama, água, estrada).
- `tests/unit/test_region_copy_paste.py` (novo): testes de recorte retangular em múltiplas camadas, colagem com recorte de bordas do mapa, respeito a camadas travadas e reversão em operação única de undo/redo.
- `tests/ui/test_editor_qol.py` (novo): testes com `pytest-qt` cobrindo conta-gotas (botão direito e `Alt + clique`), atalhos de teclado (`G`, `B`, `E`, `F`, `Ctrl+Z`, `Ctrl+Y`), toggle de grade, zoom/pan com limites seguros e atualização do minimapa.

## Decisões Técnicas e Riscos
- **Limites de zoom:** manter escala entre um mínimo seguro (ex.: `0.5`) e máximo seguro (ex.: `4.0`) para evitar divisão por zero ou travamento de renderização.
- **Conflito de botão direito:** no canvas, o botão direito aciona o conta-gotas; se alguma ferramenta usar botão direito para cancelar ação futura, priorizar o estado atual sem causar efeitos colaterais.
- **Undo/Redo de colar região:** a operação de colar em múltiplas camadas deve empilhar um único registro no histórico para que um único `Ctrl+Z` reverta todas as camadas afetadas.
- **Isolamento de `core/`:** `core/autotile.py` e `core/drawing_tools.py` não podem importar `PySide6` ou `pygame`.
