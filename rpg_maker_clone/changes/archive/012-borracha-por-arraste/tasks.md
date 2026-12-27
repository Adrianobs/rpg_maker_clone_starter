# Tasks: 012-borracha-por-arraste

- [ ] **1. Inspecionar implementação atual do pincel por arraste e preview de retângulo no canvas**
  - Ler o arquivo do canvas/editor onde o pincel por arraste, `_layer_is_locked()` e o preview de retângulo estão implementados.
  - Identificar exatamente onde ficam os handlers de mouse (`mousePressEvent`, `mouseMoveEvent`, `mouseReleaseEvent`), pintura de preview (`paintEvent`) e troca de ferramenta/camada/modo.

- [ ] **2. Implementar borracha contínua por arraste**
  - Adicionar estado de arraste contínuo da borracha com conjunto de células visitadas (ignorando células repetidas).
  - Respeitar `_layer_is_locked()` impedindo edição e registro no histórico quando a camada estiver travada.
  - Agrupar todo o traço em uma única operação no histórico de undo/redo (seguindo o mesmo padrão do pincel).

- [ ] **3. Implementar apagar em retângulo com Shift + borracha**
  - Detectar o modificador `Shift` ao pressionar o botão esquerdo com a ferramenta borracha ativa.
  - Exibir preview/contorno retangular dinâmico durante o arraste sem alterar ainda a camada ativa.
  - Ao soltar o botão esquerdo, apagar todos os tiles da camada ativa dentro do retângulo como uma única operação no histórico de undo/redo.

- [ ] **4. Garantir limpeza de estado da borracha**
  - Limpar estado de arraste e preview retangular da borracha ao trocar de ferramenta, trocar de camada ou entrar em modo de eventos/colisão.

- [ ] **5. Criar testes automatizados em `tests/ui/` com `pytest-qt`**
  - Testar arraste contínuo da borracha + undo/redo único.
  - Testar borracha em camada travada (não altera nada e não gera entrada no histórico).
  - Testar borracha com `Shift` + arraste exibindo preview retangular e apagando a região ao soltar, com undo/redo único.

- [ ] **6. Validar tudo com `verify_all.py`**
  - Executar `<PYTHON_VENV> scripts/verify_all.py` e confirmar que `check_architecture.py`, `ruff check .` e `pytest` passam sem erros.
