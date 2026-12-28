# Proposta: 020-volta-para-32x32

## Contexto e Motivação
Na mudança `018-padrao-64x64-autotile-infinito-e-assets`, o projeto migrou o tamanho padrão de tile para `64×64`. Agora, conforme o item 020 de `docs/BACKLOG.md`, o objetivo é retornar o padrão para **32×32** em todo o projeto, mantendo compatibilidade retroativa no schema (`16`, `32`, `48`, `64`).

## Escopo
1. Alterar `DEFAULT_TILE_SIZE` de `64` para `32` em todo o projeto (`core/`, `editor/`, `runtime/`, `schemas/` — se aplicável — e `scripts/generate_default_tileset.py`), garantindo que novos mapas, canvas, paleta, minimapa, colisão e runtime operem em **32×32** como padrão.
2. Atualizar `scripts/generate_default_tileset.py` e regenerar os PNGs RGBA (`tileset_padrao.png` e `autotile_padrao.png`) na resolução **32×32**.
3. Atualizar/adaptar os testes em `tests/unit/`, `tests/integration/` e `tests/ui/` que assumiam `64×64` como padrão.

## Não-escopo
- Não alterar a lógica de autotile ou ferramentas geométricas (escopo de `022-motor-autotile-e-ferramentas`).
- Não alterar o layout da paleta/toolbar/camadas do editor (escopo de `021-polimento-layout-editor`).
- Não reorganizar o conteúdo temático do gerador de tilesets além da resolução `32×32` (escopo de `023-paleta-unificada-e-gerador-autotiles`).
- Não remover suporte a `16`, `32`, `48` e `64` em `schemas/map.schema.json`.
