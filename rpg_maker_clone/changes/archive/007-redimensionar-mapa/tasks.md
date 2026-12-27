# Tasks: 007-redimensionar-mapa

- [ ] Implementar função de redimensionamento de mapa em `core/map_data.py` (validação de dimensões, expansão com `-1`, recorte em todas as 5 camadas e atualização de `largura`/`altura` compatível com `schemas/map.schema.json`).
- [ ] Adicionar ação e diálogo "Redimensionar Mapa" em `editor/main_window.py` integrando com `core/map_data.py` e atualizando o canvas do editor (e histórico/estado, se aplicável).
- [ ] Criar testes unitários em `tests/unit/test_map_resize.py` cobrindo expansão, redução, redimensionamento misto e dimensões inválidas.
- [ ] Criar testes de UI em `tests/ui/test_resize_map_ui.py` com `pytest-qt` cobrindo confirmação e cancelamento do diálogo de redimensionamento.
- [ ] Atualizar `specs/capacidades/core_dados/spec.md` e `specs/capacidades/editor_interface/spec.md` com os requisitos de `spec_delta.md`.
- [ ] Executar `<PYTHON_VENV> scripts/verify_all.py` para validar arquitetura, linter e testes.
- [ ] Mover pasta `changes/007-redimensionar-mapa/` para `changes/archive/` após conclusão.
