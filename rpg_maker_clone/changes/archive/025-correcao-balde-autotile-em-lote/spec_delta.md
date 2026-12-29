# Spec Delta: 025-correcao-balde-autotile-em-lote

## specs/capacidades/ferramentas_desenho/spec.md

### MODIFIED Requirements

#### Requirement: Recálculo em lote de autotile para formas geométricas, balde e borracha
O sistema MUST fornecer em `core/autotile.py` e `core/drawing_tools.py` operações puras para:
1. **Remoção com recálculo de vizinhos:** ao apagar uma ou mais células (clique, traço contínuo ou retângulo), atualizar os bitmasks de todos os vizinhos ortogonais e diagonais de autotile afetados.
2. **Rasterização em lote para formas geométricas:** ao preencher conjuntos de células gerados por `rectangle`, `circle`, `triangle` ou `polygon` com autotile, gravar primeiro todas as células da forma na matriz e somente depois recalcular os bitmasks de todas as células da forma e seus vizinhos afetados, retornando todas as alterações para agrupamento em uma única operação no `UndoRedoStack`.
3. **Preenchimento em lote para balde (flood fill):** ao aplicar `apply_bucket` com um autotile (`tile_id >= AUTOTILE_ID_BASE`), identificar e preencher primeiro toda a região conectada na matriz lógica (sem tratar cada célula como um clique isolado) e somente depois recalcular os bitmasks de todas as células preenchidas e de seus vizinhos ortogonais e diagonais do mesmo terreno, retornando todas as alterações para agrupamento em uma única operação no `UndoRedoStack`.

##### Scenario: Balde com autotile em área fechada calcula centro e bordas em lote
- **WHEN** `apply_bucket` é executado com um `tile_id >= AUTOTILE_ID_BASE` dentro de uma área vazia fechada (ex.: 3×3 ou maior cercada por outro tile)
- **THEN** toda a região conectada é preenchida em lote antes do recálculo de bitmask, as células internas recebem bitmask de preenchimento completo (todas as conexões ativas) e as células de borda/canto recebem máscaras externas coerentes

##### Scenario: Balde com autotile conecta vizinhos do mesmo terreno e isola terrenos diferentes
- **WHEN** `apply_bucket` preenche com autotile uma região adjacente a tiles já existentes do mesmo terreno e a tiles de outro terreno (ou tiles comuns)
- **THEN** os vizinhos ortogonais e diagonais do mesmo terreno têm seus bitmasks recalculados para conectar à nova região, enquanto tiles de outros terrenos ou tiles comuns permanecem inalterados

##### Scenario: Desfazer balde com autotile reverte região e vizinhos em passo único
- **WHEN** uma operação de balde com autotile é aplicada e o usuário aciona desfazer no `UndoRedoStack`
- **THEN** todas as células preenchidas na região conectada e todos os vizinhos recalculados retornam exatamente aos valores anteriores em um único passo

---

## specs/capacidades/editor_interface/spec.md

### MODIFIED Requirements

#### Requirement: Modo opcional de autotile ao pintar
O sistema MUST permitir selecionar terrenos de autotile diretamente na seção superior da **paleta unificada** (sem exigir uma paleta separada), operando em **32×32** com transparência RGBA. Ao clicar em um representante de terreno (`tile_id >= AUTOTILE_ID_BASE`), a lógica de bitmask 8-vizinhos isolado por terreno continua sendo aplicada em cliques, arrastes, ferramentas geométricas em lote (`rectangle`, `circle`, `triangle`, `polygon`), **balde (flood fill) em lote (`bucket`)** e borracha (clique, arraste contínuo ou `Shift` + arraste retangular) com recálculo de vizinhos em uma única operação no `UndoRedoStack`. Quando um tile fixo (`0 <= tile_id < AUTOTILE_ID_BASE`) estiver selecionado, o canvas MUST pintar/preencher o tile comum diretamente sem cair na faixa legada `TERRAIN_BASE_TILE_IDS`.

##### Scenario: Balde com autotile no editor preenche área em lote com undo único
- **WHEN** o usuário abre o `EditorMainWindow`, seleciona um autotile na paleta unificada, ativa a ferramenta Balde, clica em uma área vazia/cercada no canvas e em seguida pressiona `Ctrl+Z`
- **THEN** toda a região conectada é preenchida com bitmasks coerentes (centro preenchido e bordas recortadas) sincronizando o minimapa, e um único `Ctrl+Z` reverte integralmente a região preenchida e eventuais vizinhos recalculados
