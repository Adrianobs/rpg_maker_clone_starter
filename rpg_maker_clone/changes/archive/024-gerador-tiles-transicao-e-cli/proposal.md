# Proposal: 024-gerador-tiles-transicao-e-cli

## Objetivo
Evoluir `scripts/generate_default_tileset.py` para substituir a transparência nas bordas externas dos autotiles de terreno por transições suaves estilo RPG Maker universais, incluir novos autotiles estruturais (pisos, paredes, telhados, cercas, trilhos de trem e vegetação), oferecer interface CLI configurável por quantidade de tiles/autotiles e garantir alta variedade visual procedural de folhas pequenas (ex.: 10–15) até grandes (ex.: 400).

## Escopo
- **Entra:**
  - Refatoração de `scripts/generate_default_tileset.py` com renderização de bordas de transição estilo RPG Maker para autotiles de terreno base (sem borda externa totalmente transparente).
  - Manutenção de transparência RGBA real apenas onde estruturalmente adequado: objetos únicos/props em `tileset_padrao.png` e elementos de sobreposição (copas de árvores, cercas, trilhos, telhados, arbustos, flores).
  - Adição de autotiles estruturais na folha `autotile_padrao.png` (32×32): pisos (grama, terra, pedra/estrada, água, areia, etc.), paredes, telhados, cercas, trilhos de trem e variações de cenário/vegetação.
  - CLI via `argparse` com `--tiles N`, `--autotiles M`, `--seed S` e `--output-dir PATH`.
  - Geração procedural/paramétrica com paletas, texturas, ruído/sombreamento e combinações de estilo com alta variedade independente do tamanho solicitado (sem repetição de blocos idênticos em volumes altos como 100 ou 400).
  - Regeneração dos assets padrão em `assets/tilesets/` (`tileset_padrao.png` e `autotile_padrao.png`).
  - Expansão dos testes unitários em `tests/unit/test_tileset_generator.py`.
- **Fica fora:**
  - Qualquer alteração em `core/`, `runtime/`, `editor/` ou `schemas/`.
  - Mudanças na lógica de bitmask do motor de autotile (`core/autotile.py`).

## Critérios de Aceite (WHEN/THEN)
- **WHEN** `generate_default_autotile()` é executado **THEN** os autotiles de terreno base não possuem bordas externas totalmente transparentes (`alpha == 0`), exibindo transição suave estilo RPG Maker com textura/borda complementar.
- **WHEN** um autotile de sobreposição (cerca, trilho, copa de árvore, telhado, arbusto ou flor) ou um tile fixo de prop é gerado **THEN** a transparência RGBA real (`alpha == 0`) é preservada nas áreas de fundo.
- **WHEN** o script é executado via CLI com `--tiles N --autotiles M` (ex.: `10`, `15`, `64`, `100`, `400`) **THEN** gera PNGs RGBA válidos com dimensões múltiplas de `32×32` contendo a quantidade solicitada de tiles fixos e blocos de autotile.
- **WHEN** a folha de autotile padrão é gerada **THEN** inclui blocos distintos para pisos, paredes, telhados, cercas, trilhos de trem e vegetação.
- **WHEN** um volume maior (ex.: `64` ou `100` tiles/autotiles) é gerado **THEN** todos os itens gerados apresentam pixels/hashes distintos, demonstrando alta variedade visual sem blocos idênticos repetidos.
- **WHEN** `--seed` é informado com o mesmo valor em duas execuções **THEN** a saída PNG gerada é determinística e idêntica.
