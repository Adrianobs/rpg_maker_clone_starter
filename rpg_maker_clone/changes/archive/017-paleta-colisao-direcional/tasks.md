# Tarefas: 017-paleta-colisao-direcional

- [ ] **1. Atualizar schema e criar módulo `core/collision.py`**
  - Alterar `schemas/map.schema.json` para aceitar inteiros `0..127` em `colisao`.
  - Criar `core/collision.py` com constantes (`COLLISION_FREE`, `COLLISION_BLOCK_ALL`, `FLAG_DIRECTIONAL`, `BLOCK_UP`, `BLOCK_DOWN`, `BLOCK_LEFT`, `BLOCK_RIGHT`, `LVL_0`, `LVL_1`, `LVL_BLK`) e helpers puros.
  - Verificar compatibilidade de `core/map_data.py` (`resize_map` e criação de mapa).
  - Verificação: `<PYTHON_VENV> scripts/verify_all.py`.

- [ ] **2. Atualizar leitura direcional em `runtime/collision.py`**
  - Consultar `core/collision.py` em `runtime/collision.py` para bloquear entrada/saída conforme a direção do movimento e preservar compatibilidade com `0` e `1`.
  - Verificação: `<PYTHON_VENV> scripts/verify_all.py`.

- [ ] **3. Criar paleta dedicada `editor/collision_palette.py` e integrar na barra lateral**
  - Gerar ícones/tiles programaticamente com `QPainter`/`QPixmap` (livre, bloqueio total, combinações de 4 direções e níveis `LVL 0`, `LVL 1`, `LVL BLK`).
  - Integrar em `editor/tile_palette.py` e `editor/main_window.py` para substituir a paleta ao ativar **Editar Colisão** e restaurar a paleta de tileset do mapa ativo ao sair.
  - Verificação: `<PYTHON_VENV> scripts/verify_all.py`.

- [ ] **4. Atualizar pintura e overlay direcional em `editor/map_canvas.py`**
  - Pintar o código direcional selecionado na paleta ao usar `lápis`/`retângulo` no modo **Editar Colisão** (`borracha` continua gravando `0`).
  - Renderizar visualmente as setas/bloqueios e níveis no overlay de colisão.
  - Verificação: `<PYTHON_VENV> scripts/verify_all.py`.

- [ ] **5. Adicionar testes unitários, de integração e de UI**
  - `tests/unit/test_directional_collision.py`: schema, helpers de bitmask, `resize_map` e compatibilidade com `0`/`1`.
  - `tests/integration/test_directional_collision_runtime.py`: movimento headless respeitando direções permitidas e bloqueadas.
  - `tests/ui/test_collision_palette_ui.py`: `pytest-qt` em `EditorMainWindow()` validando troca de paleta, pintura direcional no canvas e restauração da paleta de tileset.
  - Verificação final: `<PYTHON_VENV> scripts/verify_all.py`.
