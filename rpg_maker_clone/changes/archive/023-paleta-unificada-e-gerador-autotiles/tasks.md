# Tasks: 023-paleta-unificada-e-gerador-autotiles

## 1. Gerador de Assets 32×32 RGBA
- [ ] 1.1 Reorganizar `scripts/generate_default_tileset.py` para gerar 10 terrenos conectáveis/variáveis em `autotile_padrao.png` (grama, água, areia, terra, estradas, paredes, telhados, árvores, arbustos, flores), em 32×32 PNG RGBA com transparência real.
- [ ] 1.2 Reorganizar `tileset_padrao.png` em `scripts/generate_default_tileset.py` para conter apenas objetos únicos/pontuais (portas, baús, janelas, móveis, chaminés, placas e decorações pontuais), em 32×32 PNG RGBA com transparência real.
- [ ] 1.3 Executar `<PYTHON_VENV> scripts/generate_default_tileset.py` para regenerar `assets/tilesets/autotile_padrao.png` e `assets/tilesets/tileset_padrao.png`.
- [ ] 1.4 Adicionar testes unitários em `tests/unit/test_tileset_generator.py` validando dimensões (32×32), formato PNG RGBA com transparência real e contagem de terrenos (>= 10) em `autotile_padrao.png` e `tileset_padrao.png`.

## 2. Paleta Unificada na Barra Lateral Esquerda
- [ ] 2.1 Evoluir `editor/tileset_palette.py` para exibir uma única grade responsiva (wrap vertical, `ScrollBarAlwaysOff` na horizontal) com 1 ícone representante por terreno de autotile no topo (`tile_id >= AUTOTILE_ID_BASE`) e os tiles fixos (`0..N`) logo abaixo.
- [ ] 2.2 Atualizar `editor/main_window.py` para integrar a paleta unificada na barra lateral esquerda, preservando a barra de 7 ícones de camadas acima dela, a alternância com `CollisionPalette` e a preservação de `tileset_path` / `autotile_path`.

## 3. Testes de UI e Validação Final
- [ ] 3.1 Criar `tests/ui/test_unified_palette_ui.py` com `pytest-qt` instanciando `EditorMainWindow()`, verificando:
  - exibição de apenas 1 ícone representante por terreno de autotile seguido pelos tiles fixos;
  - ausência de scrollbar horizontal (`ScrollBarAlwaysOff`);
  - clique em representante de autotile emite `tile_id >= AUTOTILE_ID_BASE`;
  - clique em tile fixo emite o ID comum (`0 <= tile_id < AUTOTILE_ID_BASE`).
- [ ] 3.2 Executar validação completa: `<PYTHON_VENV> scripts/verify_all.py`.
