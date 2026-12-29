# Proposal: 025-correcao-balde-autotile-em-lote

## Objetivo
Corrigir a ferramenta Balde (`apply_bucket`) e sua integração no `MapCanvas` para que, ao preencher uma região conectada com um autotile (`tile_id >= AUTOTILE_ID_BASE`), toda a área conectada seja primeiro identificada e preenchida na matriz lógica, recalculando o bitmask de todas as células preenchidas e de seus vizinhos do mesmo terreno apenas ao final, em uma única operação no `UndoRedoStack`.

## Escopo
- **Entra nesta mudança:**
  - Correção da lógica de flood fill em lote para autotiles em `core/drawing_tools.py` e `core/autotile.py`, evitando o cálculo célula a célula (que gera visual de cliques isolados).
  - Integração da operação em lote no `editor/map_canvas.py` ao usar a ferramenta Balde com autotile ativo, mantendo sincronização com `minimap`, `layer_panel` e `event_inspector`, respeitando camada travada e agrupando todas as alterações (região preenchida + vizinhos recalculados) em um único passo de `UndoRedoStack`.
  - Testes unitários em `tests/unit/` validando preenchimento em lote de área fechada com autotile (centro conectado, bordas recortadas, vizinhos do mesmo terreno e isolamento entre terrenos).
  - Teste real de UI em `tests/ui/` com `pytest-qt` instanciando `EditorMainWindow()`, selecionando um autotile, aplicando a ferramenta Balde em uma área vazia/cercada e verificando máscaras, sincronização e `Ctrl+Z` em passo único.
- **Fica explicitamente fora:**
  - Alterações em `runtime/` ou em `schemas/`.
  - Mudanças na paleta unificada ou no gerador de tilesets (`scripts/generate_default_tileset.py`).
  - Suporte a grade hexagonal/isométrica (item `026`).

## Critérios de Aceite (WHEN/THEN)
- **WHEN** o usuário aplica `apply_bucket` com um `tile_id >= AUTOTILE_ID_BASE` dentro de uma área fechada vazia (ex.: retângulo 3×3 ou maior cercado por parede) **THEN** todas as células da região conectada são preenchidas em lote antes do recálculo de bitmask, resultando em células internas com todas as conexões ativas e células de borda com recortes coerentes.
- **WHEN** a região preenchida pelo balde encosta em tiles já existentes do mesmo terreno de autotile **THEN** os vizinhos adjacentes (ortogonais e diagonais) do mesmo terreno também têm seus bitmasks recalculados, sem conectar terrenos diferentes nem tiles comuns.
- **WHEN** o usuário aplica a ferramenta Balde com um autotile ativo no `EditorMainWindow` via interação real de UI (`pytest-qt`) e pressiona `Ctrl+Z` **THEN** toda a região preenchida e os vizinhos recalculados são revertidos em uma única operação no histórico de desfazer.
- **WHEN** o usuário aplica a ferramenta Balde com um tile comum (`0 <= tile_id < AUTOTILE_ID_BASE`) **THEN** o comportamento clássico de flood fill é mantido intacto, sem acionar recálculo de bitmask de autotile.
- **WHEN** o usuário tenta aplicar o Balde com autotile em uma camada travada **THEN** nenhuma célula é alterada e nenhuma operação é registrada no `UndoRedoStack`.
