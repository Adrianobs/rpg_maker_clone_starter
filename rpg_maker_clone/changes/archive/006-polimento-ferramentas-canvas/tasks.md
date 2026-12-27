# Tasks: 006-polimento-ferramentas-canvas

- [ ] Inspecionar os arquivos de canvas em `editor/` e o suporte a operações em lote em `core/drawing_tools.py` / `core/history.py`
- [ ] Implementar pintura contínua por arraste na ferramenta pincel/lápis (`mousePressEvent`, `mouseMoveEvent`, `mouseReleaseEvent`), ignorando células repetidas e registrando o traço inteiro como uma única entrada de undo/redo
- [ ] Garantir que o pincel por arraste respeite o bloqueio de camada travada e limpe o estado ao trocar de ferramenta
- [ ] Implementar pré-visualização dinâmica durante o arraste para as ferramentas de retângulo e círculo no canvas, seguindo o padrão visual já usado em triângulo e polígono e confirmando a forma ao soltar o botão esquerdo
- [ ] Adicionar testes automatizados em `tests/ui/` com `pytest-qt` simulando arraste do mouse (`mousePress`, `mouseMove`, `mouseRelease`) para:
  - pincel contínuo em múltiplas células + undo/redo em operação única
  - pincel contínuo em camada travada sem alteração
  - preview dinâmico e confirmação de retângulo e círculo
- [ ] Atualizar `specs/capacidades/editor_interface/spec.md` e `specs/capacidades/ferramentas_desenho/spec.md` com os requisitos modificados do `spec_delta.md`
- [ ] Executar `<PYTHON_VENV> scripts/verify_all.py` e garantir que arquitetura, linter e testes passem sem erros
- [ ] Mover `changes/006-polimento-ferramentas-canvas/` para `changes/archive/` após conclusão
