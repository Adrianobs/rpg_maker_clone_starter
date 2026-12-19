# Tasks 003: Interface do Editor

Cada tarefa deve ser executada em uma sessão pequena e independente.

## Tarefa 1: Painel seletor das 5 camadas
- Criar `editor/layer_panel.py` com lista das 5 camadas e controles de visibilidade, opacidade e trava de edição.
- Validar:
  - `<PYTHON_VENV> scripts/check_architecture.py`
  - `<PYTHON_VENV> -m ruff check .`

## Tarefa 2: Canvas de edição com ferramentas e desfazer/refazer
- Criar `editor/map_canvas.py` integrando `core/drawing_tools.py` (lápis, borracha, balde, retângulo, círculo, triângulo por 3 cliques e polígono livre com pré-visualização) e histórico de desfazer/refazer.
- Respeitar a trava de edição da camada ativa.
- Validar:
  - `<PYTHON_VENV> scripts/check_architecture.py`
  - `<PYTHON_VENV> -m ruff check .`

## Tarefa 3: Janela principal com QSplitter para wide e ultrawide
- Criar `editor/main_window.py` organizando paleta de tileset, canvas central, `LayerPanel` e inspetor em `QSplitter` redimensionáveis, com barra de ferramentas para seleção de ferramenta e ações de desfazer/refazer.
- Atualizar `editor/__init__.py` se necessário para exportar os novos símbolos.
- Validar:
  - `<PYTHON_VENV> scripts/check_architecture.py`
  - `<PYTHON_VENV> -m ruff check .`

## Tarefa 4: Testes automatizados de interface com pytest-qt
- Criar `tests/ui/test_editor_interface.py` simulando:
  - redimensionamento dos divisores `QSplitter`;
  - controles de visibilidade, opacidade e trava de edição no `LayerPanel`;
  - cliques do mouse no `MapCanvas` com ferramentas de `core/drawing_tools.py` (incluindo pré-visualização de polígono/triângulo);
  - desfazer e refazer.
- Validar:
  - `<PYTHON_VENV> -m pytest tests/ui`
  - `<PYTHON_VENV> scripts/check_architecture.py`
  - `<PYTHON_VENV> -m ruff check .`
