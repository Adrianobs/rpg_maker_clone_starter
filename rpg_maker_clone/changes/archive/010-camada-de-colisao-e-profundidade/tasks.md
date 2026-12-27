# Tasks: 010-camada-de-colisao-e-profundidade

- [ ] Atualizar `schemas/map.schema.json` adicionando a propriedade opcional `colisao` (matriz 2D de `0`/`1`) e o valor `mesma_altura` ao enum `posicao_vertical`.
- [ ] Atualizar `core/map_data.py` para inicializar `colisao` com `0`, definir profundidade padrão `2 abaixo_jogador + 1 mesma_altura + 2 acima_jogador` em novos mapas e redimensionar `colisao` corretamente em `resize_map`.
- [ ] Adicionar testes unitários em `tests/unit/` cobrindo criação, validação de schema, compatibilidade retroativa, profundidade padrão das 5 camadas e redimensionamento de `colisao`.
- [ ] Executar `<PYTHON_VENV> scripts/verify_all.py` e garantir `VERIFY_ALL: OK`.
- [ ] Atualizar `runtime/collision.py` (e ordenação de camadas no `runtime/`) para consultar `map_data["colisao"]` nos bloqueios e respeitar o grupo `mesma_altura`, mantendo o overlay invisível no jogo.
- [ ] Adicionar testes de integração headless em `tests/integration/` validando bloqueio em células `1` e passagem livre em células `0`.
- [ ] Executar `<PYTHON_VENV> scripts/verify_all.py` e garantir `VERIFY_ALL: OK`.
- [ ] Implementar o modo **Editar Colisão** em `editor/map_canvas.py` e `editor/main_window.py` com overlay vermelho semitransparente e suporte a `lápis`, `borracha` e `retângulo` sem alterar as 5 camadas visuais.
- [ ] Adicionar testes de UI com `pytest-qt` em `tests/ui/` cobrindo ativação do modo, pintura/apagamento em `colisao` e preservação intacta das camadas de tiles.
- [ ] Executar `<PYTHON_VENV> scripts/verify_all.py` e garantir `VERIFY_ALL: OK`.
- [ ] Atualizar as specs vivas afetadas, marcar o item em `docs/BACKLOG.md` e mover `changes/010-camada-de-colisao-e-profundidade/` para `changes/archive/` após auditoria aprovada.
