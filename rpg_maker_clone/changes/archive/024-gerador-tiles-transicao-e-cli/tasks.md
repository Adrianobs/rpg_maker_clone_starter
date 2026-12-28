# Tasks: 024-gerador-tiles-transicao-e-cli

- [ ] Refatorar `_draw_autotile_variant` em `scripts/generate_default_tileset.py` para suportar renderização de terrenos base com transição suave estilo RPG Maker (sem borda externa totalmente transparente), mantendo transparência RGBA real apenas em elementos de sobreposição.
- [ ] Adicionar renderizadores estruturais dedicados em `scripts/generate_default_tileset.py` para cercas conectáveis, trilhos de trem conectáveis, paredes, telhados e variações de pisos/vegetação.
- [ ] Implementar geração procedural/paramétrica com paletas, padrões de textura e `--seed` para alta variedade visual em volumes pequenos (10–15) até grandes (400).
- [ ] Adicionar CLI com `argparse` (`--tiles`, `--autotiles`, `--seed`, `--output-dir`) preservando compatibilidade com as funções `generate_default_tileset()` e `generate_default_autotile()`.
- [ ] Regenerar `assets/tilesets/tileset_padrao.png` e `assets/tilesets/autotile_padrao.png` usando o script atualizado.
- [ ] Expandir `tests/unit/test_tileset_generator.py` cobrindo CLI (`10`, `15`, `64`/`100`), dimensões 32×32 RGBA, categorias estruturais, ausência de borda transparente nos terrenos base, determinismo por `--seed` e variedade por hashes.
- [ ] Atualizar `specs/capacidades/core_dados/spec.md` com o delta aprovado em `spec_delta.md`.
- [ ] Executar `<PYTHON_VENV> scripts/verify_all.py` e confirmar todos os checks verdes.
