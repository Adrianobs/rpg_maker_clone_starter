# Tasks: 018-padrao-64x64-autotile-infinito-e-assets

1. **Padronizar `64×64` em `core/` e schemas:**
   - Definir `DEFAULT_TILE_SIZE = 64` em `core/map_data.py` (e `core/project_data.py`), mantendo `enum: [16, 32, 48, 64]` nos schemas para compatibilidade retroativa.
   - Verificação: `<PYTHON_VENV> scripts/verify_all.py`

2. **Implementar folha de autotile vertical infinita e bitmask por terreno em `core/`:**
   - Adicionar/atualizar `core/autotile.py` com `AUTOTILE_ID_BASE`, layout `4×4` por bloco de terreno (altura vertical livre), `get_terrain_index(tile_id)` e cálculo de bitmask `0..15` estritamente isolado por terreno.
   - Criar testes unitários em `tests/unit/` cobrindo isolamento entre terrenos e múltiplos blocos verticais.
   - Verificação: `<PYTHON_VENV> scripts/verify_all.py`

3. **Atualizar gerador de assets para `64×64` RGBA detalhado:**
   - Atualizar o script gerador em `scripts/` para produzir em PNG RGBA (com transparência real, sombreamento, textura e bordas orgânicas):
     - Ao menos um tileset temático `64×64` (pisos, muros, telhados, árvores, montanhas e decorações com fundo transparente).
     - Uma folha dedicada de autotile `64×64` com largura fixa `4 × 64 = 256` px e altura dinâmica contendo blocos completos para grama, água com borda orgânica, estrada de terra e parede/telhado.
   - Regenerar os arquivos em `assets/tilesets/`.
   - Verificação: `<PYTHON_VENV> scripts/verify_all.py`

4. **Integrar folha de autotile RGBA e padrão `64×64` no `editor/`:**
   - Atualizar paleta de tileset, paleta de autotile (com rolagem vertical), canvas e minimapa para `64×64` com transparência RGBA.
   - Garantir que pincel, arraste contínuo e retângulo no modo autotile apliquem o bitmask isolado por terreno sem puxar vizinhos de outros tipos.
   - Criar/atualizar testes `tests/ui/` validando paleta vertical, transparência e sincronização entre `canvas`, `minimap`, `layer_panel` e `event_inspector`.
   - Verificação: `<PYTHON_VENV> scripts/verify_all.py`

5. **Integrar carregamento e renderização RGBA de autotile `64×64` no `runtime/`:**
   - Atualizar o carregador/renderizador do `runtime/` para fatiar `tileset_path` e `autotile_path` em `64×64` com `SRCALPHA`/canal alfa real, resolver `tile_id >= AUTOTILE_ID_BASE` e aplicar fallback seguro caso o PNG não exista.
   - Criar/atualizar testes `tests/integration/` com `SDL_VIDEODRIVER=dummy`.
   - Verificação: `<PYTHON_VENV> scripts/verify_all.py`
