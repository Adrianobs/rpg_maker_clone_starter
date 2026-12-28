# Tasks: 014-redesign-interface-barra-unica

- [ ] Criar utilitário de ícones programáticos em `editor/icons.py` (`QPainter` / `QStyle`, sem arquivos externos) para ferramentas de edição e ações de desfazer/refazer.
- [ ] Criar componente reutilizável de seção colapsável em `editor/collapsible_section.py` com cabeçalho clicável (minimizar/expandir) e suporte a layout dentro de `QSplitter`.
- [ ] Atualizar a `QToolBar` do `EditorMainWindow` para usar ícones limpos e tooltips descritivos no lugar de botões de texto longo.
- [ ] Remover a barra lateral direita e consolidar `LayerPanel`, `MinimapWidget` e `EventInspector` na barra lateral esquerda com `QSplitter` vertical e seções colapsáveis (incluindo espaço/placeholder para Árvore de Mapas).
- [ ] Implementar visibilidade contextual do `EventInspector`: exibir apenas quando um evento estiver selecionado e ocultar automaticamente ao clicar em tile vazio ou trocar de camada/modo.
- [ ] Garantir que `canvas`, `minimap`, `layer_panel` e `event_inspector` permaneçam sincronizados na mesma referência de `map_data`.
- [ ] Criar testes de UI em `tests/ui/test_redesign_barra_unica.py` com `pytest-qt` abrindo `EditorMainWindow()` real (ícones/tooltips na toolbar, ausência de barra direita, colapso/expansão dos painéis na barra esquerda, visibilidade contextual do `EventInspector` ao selecionar/desselecionar evento e ao trocar de camada).
- [ ] Executar `<PYTHON_VENV> scripts/verify_all.py` e garantir que `check_architecture.py`, `ruff check .` e `pytest` passem sem erros.
- [ ] Atualizar `specs/capacidades/editor_interface/spec.md` com o `spec_delta.md` e mover a pasta para `changes/archive/` após validação final.
