# Tarefas: 020-volta-para-32x32

- [ ] **1. Atualizar `DEFAULT_TILE_SIZE` em `core/` e conferir `schemas/`**
  - Alterar `DEFAULT_TILE_SIZE` de `64` para `32` em `core/` e ajustar eventuais fallbacks literais `64`.
  - Confirmar em `schemas/map.schema.json` que `enum: [16, 32, 48, 64]` permanece preservado.
  - Verificação: `<PYTHON_VENV> scripts/check_architecture.py` e `<PYTHON_VENV> -m pytest tests/unit`.

- [ ] **2. Atualizar `editor/` e `runtime/` para padrão `32×32`**
  - Atualizar referências/fallbacks de tamanho padrão de tile em `editor/` (canvas, paleta, autotile, colisão, minimapa) e `runtime/` (carregamento, renderização, colisão, CLI).
  - Verificação: `<PYTHON_VENV> scripts/check_architecture.py`.

- [ ] **3. Atualizar `scripts/generate_default_tileset.py` e regenerar assets RGBA em `32×32`**
  - Ajustar o script gerador para `32×32`.
  - Executar `<PYTHON_VENV> scripts/generate_default_tileset.py` e confirmar que `assets/tilesets/tileset_padrao.png` e `assets/tilesets/autotile_padrao.png` são múltiplos de `32` e preservam canal alfa RGBA.
  - Verificação: inspecionar dimensões dos PNGs gerados via Python.

- [ ] **4. Adaptar testes em `tests/unit/`, `tests/integration/` e `tests/ui/`**
  - Atualizar asserções que esperavam `tamanho_tile == 64` como padrão para `32`.
  - Garantir teste de compatibilidade retroativa para `tamanho_tile == 64` no schema.
  - Verificação: `<PYTHON_VENV> scripts/verify_all.py`.

- [ ] **5. Validação final completa**
  - Executar `<PYTHON_VENV> scripts/verify_all.py` (arquitetura, ruff e pytest completo) e garantir saída sem erros.
