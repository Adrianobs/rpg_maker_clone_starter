# Tasks: 011-qualidade-de-vida-editor

## 1. Lógica pura em `core/`
- [ ] **1.1** Criar `core/autotile.py` com cálculo puro de bitmask de vizinhos e mapeamento de bordas/cantos para grama, água e estrada.
  - Verificação: `<PYTHON_VENV> scripts/check_architecture.py`
- [ ] **1.2** Adicionar em `core/drawing_tools.py` as funções `copy_region` e `paste_region` para recorte e carimbo retangular em múltiplas camadas (com recorte nos limites do mapa e retorno de deltas para undo/redo único).
  - Verificação: `<PYTHON_VENV> scripts/check_architecture.py`
- [ ] **1.3** Criar testes unitários em `tests/unit/test_autotile.py` e `tests/unit/test_region_copy_paste.py`.
  - Verificação: `<PYTHON_VENV> -m pytest tests/unit/test_autotile.py tests/unit/test_region_copy_paste.py`

## 2. Conta-gotas, Grade, Zoom/Pan e Atalhos no Editor
- [ ] **2.1** Atualizar `editor/palette.py` (se necessário) para permitir seleção programática de `tile_id` e conectar o sinal de conta-gotas.
- [ ] **2.2** Implementar em `editor/canvas.py`:
  - Conta-gotas (botão direito ou `Alt + clique`) com fallback para primeira camada visível não vazia.
  - Zoom (`Ctrl + roda do mouse`) com limites seguros e Pan (botão do meio ou `Espaço + arraste`).
  - Estado `show_grid` e desenho opcional da grade de tiles.
  - Emissão de sinal de mudança de viewport (`viewport_changed`).
- [ ] **2.3** Adicionar em `editor/main_window.py` os atalhos `G` (grade), `B` (pincel), `E` (borracha), `F` (balde), `Ctrl+Z` (desfazer) e `Ctrl+Y` (refazer).
  - Verificação: `<PYTHON_VENV> -m ruff check editor/`

## 3. Minimapa, Copiar/Colar Região e Autotile na UI
- [ ] **3.1** Criar `editor/minimap.py` exibindo visão geral do mapa e retângulo da área visível atual, acoplando-o em `editor/main_window.py`.
- [ ] **3.2** Integrar em `editor/canvas.py` e `editor/main_window.py` a seleção retangular para copiar e colar região em múltiplas camadas como operação única de undo/redo.
- [ ] **3.3** Integrar em `editor/canvas.py` e `editor/main_window.py` o toggle opcional de autotile usando `core/autotile.py`.
  - Verificação: `<PYTHON_VENV> -m ruff check .`

## 4. Testes de UI e Validação Final
- [ ] **4.1** Criar `tests/ui/test_editor_qol.py` com `pytest-qt` testando conta-gotas, atalhos de teclado, toggle de grade, zoom/pan (com limites seguros) e minimapa.
  - Verificação: `<PYTHON_VENV> -m pytest tests/ui/test_editor_qol.py`
- [ ] **4.2** Executar validação completa do projeto.
  - Verificação: `<PYTHON_VENV> scripts/verify_all.py`
