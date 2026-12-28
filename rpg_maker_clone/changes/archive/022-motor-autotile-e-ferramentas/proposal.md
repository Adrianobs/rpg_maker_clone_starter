# Proposal: 022-motor-autotile-e-ferramentas

## Objetivo
Evoluir o motor de autotile e sua integração com as ferramentas de desenho do editor para que:
1. A borracha (clique, arraste contínuo e `Shift` + arraste retangular) recalcule automaticamente o bitmask dos vizinhos ortogonais e diagonais afetados em operação única de histórico.
2. As ferramentas geométricas (`rectangle`, `circle`, `triangle`, `polygon`) rasterizem toda a forma em lote antes de recalcular o bitmask dos tiles desenhados e seus vizinhos, eliminando o aspecto de "vários cliques isolados".
3. O cálculo de bitmask em `core/autotile.py` passe a considerar vizinhança diagonal e cantos internos (8-vizinhos) quando tiles do mesmo terreno se tocam pela quina, mantendo compatibilidade com a folha de autotile e com `scripts/generate_default_tileset.py`.

## Escopo
### Entra nesta mudança
- Evolução do cálculo de bitmask em `core/autotile.py` para suportar vizinhança ortogonal + diagonal (cantos internos / blob 8-vizinhos) mantendo isolamento estrito por `terrain_index` e separação de tiles comuns (`< AUTOTILE_ID_BASE`).
- Funções puras em `core/autotile.py` para aplicação em lote de autotile (rasterização completa + recálculo de toda a região e contorno 8-vizinhos) e remoção em lote com recálculo de vizinhos 8-vizinhos.
- Integração na borracha do `editor/` (clique, arraste contínuo e `Shift` + arraste retangular) para recalcular vizinhos de autotile afetados, agrupando tudo em uma única operação no `UndoRedoStack`.
- Integração nas ferramentas geométricas (`rectangle`, `circle`, `triangle`, `polygon`) do `editor/` para aplicar autotile em lote (rasteriza forma completa -> recalcula bitmasks da forma e vizinhos) em uma única operação no `UndoRedoStack`.
- Atualização de `scripts/generate_default_tileset.py` e regeneração de `assets/tilesets/autotile_padrao.png` (32×32 RGBA) compatível com as variantes de cantos internos/diagonais, além de fallback seguro para folhas legadas de 16 variantes.
- Testes unitários em `tests/unit/` e testes reais de UI em `tests/ui/` com `pytest-qt` abrindo `EditorMainWindow()`.

### Fica explicitamente fora
- Unificação visual da paleta de autotiles e tiles fixos em uma única paleta contínua (item `023-paleta-unificada-e-gerador-autotiles`).
- Reorganização temática completa de novos terrenos/objetos no gerador de assets além do suporte às variantes de cantos internos/diagonais nos terrenos existentes (item `023`).
- Alterações no formato de persistência de `schemas/map.schema.json` (os `tile_id` continuam inteiros `>= AUTOTILE_ID_BASE` compatíveis com o schema atual).

## Critérios de Aceite (WHEN/THEN)
- **WHEN** o usuário apaga um ou mais tiles de autotile com a borracha (clique, arraste contínuo ou `Shift` + arraste retangular)
  **THEN** as células apagadas recebem `-1`, todos os vizinhos ortogonais e diagonais de autotile afetados têm seus bitmasks recalculados automaticamente e um único `Ctrl+Z` reverte tanto a remoção quanto os bitmasks dos vizinhos.
- **WHEN** o usuário desenha um retângulo, círculo, triângulo ou polígono com o modo `Autotile` ativo e um terreno de autotile selecionado
  **THEN** todos os tiles da forma são rasterizados primeiro e o bitmask é recalculado em lote para toda a forma e seus vizinhos afetados em uma única operação no `UndoRedoStack`, formando uma região contínua sem bordas internas artificiais.
- **WHEN** dois ou mais tiles do mesmo terreno de autotile formam uma quina interna (ortogonais presentes e diagonal ausente)
  **THEN** `core/autotile.py` calcula o bitmask considerando os vizinhos diagonais válidos e seleciona a variante correspondente de canto interno sem misturar terrenos diferentes nem tiles comuns.
- **WHEN** a camada ativa está travada ou o tile selecionado é um tile comum (`0 <= tile_id < AUTOTILE_ID_BASE`)
  **THEN** a borracha em camada travada não altera nenhuma célula e as ferramentas geométricas com tile comum não acionam recálculo de autotile.
