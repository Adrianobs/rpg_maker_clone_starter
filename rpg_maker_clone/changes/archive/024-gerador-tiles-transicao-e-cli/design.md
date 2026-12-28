# Design: 024-gerador-tiles-transicao-e-cli

## Arquivos a Criar / Alterar
- `scripts/generate_default_tileset.py` — refatorar geração de autotiles (transição universal estilo RPG Maker para terrenos base, novos tipos estruturais: cercas, trilhos, paredes, telhados, pisos, vegetação), adicionar gerador procedural/paramétrico com paletas e variações sem repetição, adicionar CLI com `argparse` (`--tiles`, `--autotiles`, `--seed`, `--output-dir`).
- `assets/tilesets/tileset_padrao.png` — asset padrão 32×32 RGBA regenerado pelo script.
- `assets/tilesets/autotile_padrao.png` — folha padrão 32×32 RGBA regenerada pelo script com transições de terreno e novos autotiles estruturais.
- `tests/unit/test_tileset_generator.py` — expandir testes unitários cobrindo CLI, dimensões, RGBA, categorias estruturais, ausência de borda transparente nos terrenos base, determinismo por `--seed` e variedade por hash.
- `specs/capacidades/core_dados/spec.md` — atualizar requisito `Reorganização dos assets padrão 32x32 RGBA gerados` após implementação (conforme `spec_delta.md`).

Nenhum arquivo em `core/`, `runtime/`, `editor/` ou `schemas/` será alterado.

## Arquitetura do Gerador (`scripts/generate_default_tileset.py`)
1. **Categorias de Autotile (`kind`)**:
   - `"terrain"` (opaco com transição estilo RPG Maker): grama, água, areia, terra, pedra/estrada e variações procedurais (neve, pântano, musgo, lava, paralelepípedo, etc.). As bordas externas das variantes **não** ficam transparentes: utilizam uma camada de fundo/transição complementar (textura escurecida/orgânica ou mescla com subcamada de solo) que permite transição suave contra qualquer terreno adjacente.
   - `"wall"` / `"roof"` (estruturais): paredes de tijolo/pedra/madeira e telhados com telhas/sombreamento (telhados e beirais mantêm recorte RGBA apenas onde há sobreposição estrutural).
   - `"overlay_connect"` (sobreposição conectável RGBA real): cercas (madeira/pedra/ferro), trilhos de trem (dormentes + trilhos metálicos conectados segundo o `mask` N/E/S/W), árvores (copas), arbustos e flores.
2. **CLI com `argparse`**:
   - `--tiles INT` (padrão: `32`, aceita `>= 1`, testado de `10`/`15` até `400`).
   - `--autotiles INT` (padrão: `>= 12`, aceita `>= 1`, testado de `10`/`15` até `400`).
   - `--seed INT` (padrão: `42`) para reprodutibilidade determinística.
   - `--output-dir PATH` (padrão: `assets/tilesets`).
   - Assinaturas de `generate_default_tileset(output_path=None, count=..., seed=...)` e `generate_default_autotile(output_path=None, count=..., seed=...)` mantêm compatibilidade retroativa quando chamadas sem novos argumentos.
3. **Alta variedade procedural**:
   - Catálogo base ordenado com os tipos mais essenciais e distintos primeiro (para que pedidos pequenos como `10` ou `15` já tragam pisos, paredes, telhados, cercas, trilhos e props variados).
   - Para quantidades acima do catálogo base (ex.: `64`, `100`, `400`), gerar variações paramétricas usando `random.Random(seed)` com: deslocamento de matiz/luminosidade em paletas temáticas, padrões de textura (ruído, tijolos, tábuas, ondas, seixos, folhagem, hachura), densidade de detalhes e variantes de borda/sombra — garantindo hashes únicos entre todos os blocos/tiles gerados.

## Contratos e Schemas
- Nenhum schema em `schemas/` é alterado.
- Fronteiras de camada mantidas: apenas `scripts/`, `assets/` e `tests/`. O script continua importando apenas constantes/funções puras de `core.autotile` e biblioteca padrão do Python (`argparse`, `random`, `struct`, `zlib`, `pathlib`).

## Riscos e Regressão
- **Tempo de execução em `--tiles 400 --autotiles 400`:** Manter loops de desenho eficientes em `bytearray` sem dependências externas e compressão zlib padrão para que volumes grandes rodem rapidamente.
- **Compatibilidade com testes existentes:** Preservar as assinaturas padrão de `generate_default_tileset(output_path)` e `generate_default_autotile(output_path)`, largura `AUTOTILE_COLS * 32`, altura múltipla de `AUTOTILE_BLOCK_ROWS * 32` e `color_type == 6` (RGBA).
