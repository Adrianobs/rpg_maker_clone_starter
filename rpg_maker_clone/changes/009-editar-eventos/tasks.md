# Tasks: 009-editar-eventos

- [ ] Localizar no `editor/` o fluxo atual de clique em célula no modo de eventos, o inspetor visual de evento e a rotina de salvamento na lista `eventos` do mapa.
- [ ] Implementar a detecção de evento existente na célula clicada `(x, y)` no modo de eventos, carregando sprite, posição, direção, rota de movimento, páginas condicionais e comandos no inspetor sem alterar os tiles das camadas.
- [ ] Implementar a atualização in-place do evento selecionado ao salvar alterações no inspetor, evitando duplicação na mesma coordenada e preservando compatibilidade com `core/`, `runtime/` e `schemas/map.schema.json`.
- [ ] Garantir a limpeza/repopulação segura dos campos do inspetor ao alternar entre eventos diferentes ou para uma célula vazia.
- [ ] Adicionar testes automatizados de UI com `pytest-qt` em `tests/ui/` cobrindo: seleção de evento existente, edição de propriedades/páginas/comandos, salvamento in-place sem duplicata e reabertura com valores atualizados.
- [ ] Atualizar `specs/capacidades/editor_interface/spec.md` com os requisitos consolidados de `spec_delta.md`.
- [ ] Executar `<PYTHON_VENV> scripts/verify_all.py` e garantir passagem sem erros (`check_architecture.py`, `ruff check .` e `pytest`).
- [ ] Mover `changes/009-editar-eventos/` para `changes/archive/` após conclusão e aprovação.
