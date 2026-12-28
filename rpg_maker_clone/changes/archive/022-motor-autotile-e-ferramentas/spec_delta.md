# Spec Delta: 022-motor-autotile-e-ferramentas

## Alvo: `specs/capacidades/core_dados/spec.md`

### MODIFIED Requirements

#### Requirement: Endereçamento e bitmask de autotile isolado por terreno
O sistema MUST separar estritamente os índices de autotile (`tile_id >= AUTOTILE_ID_BASE`) dos tiles comuns (`0 <= tile_id < AUTOTILE_ID_BASE`) e calcular o bitmask de **8 vizinhos** (4 ortogonais: N, E, S, W + 4 diagonais: NE, SE, SW, NW, onde cada bit diagonal só é ativado quando os dois vizinhos ortogonais adjacentes também pertencem ao mesmo terreno) considerando exclusivamente vizinhos pertencentes ao mesmo bloco vertical de terreno (`terrain_index`), sem conectar terrenos diferentes nem tiles comuns. Tiles comuns na faixa `0..31` MUST NOT acionar fallback para a faixa legada `TERRAIN_BASE_TILE_IDS` durante pintura em modo autotile. O mapeamento de variantes MUST suportar cantos internos/diagonais na folha vertical infinita de 4 colunas e oferecer fallback seguro para a máscara cardinal (`0..15`) quando uma folha PNG legada de 16 variantes for utilizada.

##### Scenario: Canto interno detectado quando vizinho diagonal está ausente
- **WHEN** um tile de autotile possui todos os vizinhos ortogonais do mesmo terreno, mas o vizinho diagonal `NE` é vazio ou de outro terreno
- **THEN** `core/autotile.py` produz uma máscara/variante distinta da variante totalmente preenchida, representando o canto interno em `NE`

##### Scenario: Vizinho diagonal ignorado sem os dois ortogonais adjacentes
- **WHEN** um tile de autotile possui um vizinho do mesmo terreno apenas na diagonal `NE`, sem os dois ortogonais `N` e `E` do mesmo terreno
- **THEN** o bit diagonal `NE` permanece `0` no cálculo do bitmask

##### Scenario: Cálculo de bitmask não mistura terrenos diferentes
- **WHEN** uma célula do terreno `grama` (`terrain_index = 0`) está adjacente (ortogonal ou diagonalmente) a uma célula do terreno `agua` (`terrain_index = 1`) ou a um tile comum
- **THEN** os bits correspondentes a esses vizinhos permanecem `0` e apenas vizinhos do terreno `grama` ativam bits de conexão

##### Scenario: Endereçamento em folha de autotile infinita na vertical com cantos internos
- **WHEN** um tile pertence ao terreno `terrain_index = k` (para qualquer `k >= 0`) e variante `variant_index` mapeada pelo bitmask 8-vizinhos
- **THEN** o recorte mapeia para `col = variant_index % 4` e `row = k * (AUTOTILE_STRIDE // 4) + (variant_index // 4)` sem limite máximo de blocos verticais

---

## Alvo: `specs/capacidades/ferramentas_desenho/spec.md`

### ADDED Requirements

#### Requirement: Recálculo em lote de autotile para formas geométricas e borracha
O sistema MUST fornecer em `core/autotile.py` operações puras para:
1. **Remoção com recálculo de vizinhos:** ao apagar uma ou mais células (clique, traço contínuo ou retângulo), atualizar os bitmasks de todos os vizinhos ortogonais e diagonais de autotile afetados.
2. **Rasterização em lote para formas geométricas:** ao preencher conjuntos de células gerados por `rectangle`, `circle`, `triangle` ou `polygon` com autotile, gravar primeiro todas as células da forma na matriz e somente depois recalcular os bitmasks de todas as células da forma e seus vizinhos afetados, retornando todas as alterações para agrupamento em uma única operação no `UndoRedoStack`.

##### Scenario: Remoção de tile de autotile recalcula vizinhos ortogonais e diagonais
- **WHEN** uma célula central de um bloco 3×3 de autotile é apagada para `-1`
- **THEN** todos os 8 vizinhos (ortogonais e diagonais) do mesmo terreno têm seus bitmasks recalculados para refletir a ausência do centro

##### Scenario: Rasterização em lote de forma geométrica evita bordas internas isoladas
- **WHEN** um retângulo ou círculo de autotile é aplicado em lote sobre uma região vazia
- **THEN** os tiles internos da forma recebem bitmask de preenchimento interno e os tiles da borda recebem bitmasks coerentes com a forma completa, sem aspecto de cliques isolados

##### Scenario: Desfazer operação em lote reverte forma e vizinhos
- **WHEN** uma operação de borracha ou forma geométrica com autotile é aplicada ao lado de tiles existentes e o usuário aciona desfazer
- **THEN** tanto as células desenhadas/apagadas quanto todos os vizinhos recalculados retornam exatamente aos seus valores anteriores

---

## Alvo: `specs/capacidades/editor_interface/spec.md`

### MODIFIED Requirements

#### Requirement: Modo opcional de autotile ao pintar
O sistema MUST oferecer paleta/seleção separada para a **folha de autotile infinita na vertical** (`autotile_path`) em **32×32** com transparência RGBA e, quando o modo de autotile estiver ativo, aplicar a lógica de autotile exclusivamente quando o tile selecionado pertencer à folha de autotile (`tile_id >= AUTOTILE_ID_BASE`), aplicando o bitmask 8-vizinhos isolado por terreno ao pintar com clique, arraste contínuo e **em lote nas ferramentas geométricas (`rectangle`, `circle`, `triangle`, `polygon`)** em uma única operação no `UndoRedoStack`. Ao usar a **borracha** (clique, arraste contínuo ou `Shift` + arraste retangular) sobre tiles de autotile, o editor MUST recalcular automaticamente os vizinhos ortogonais e diagonais afetados em uma única operação no `UndoRedoStack`. Quando o modo `Autotile` estiver ligado e um tile comum (`0..31`) estiver selecionado, o canvas MUST pintar o tile comum diretamente sem cair na faixa legada `TERRAIN_BASE_TILE_IDS`.

##### Scenario: Borracha com clique, arraste contínuo e Shift + retângulo recalcula vizinhos com undo único
- **WHEN** o usuário apaga tiles de autotile no canvas usando a borracha (clique, arraste contínuo ou `Shift` + arraste retangular) e depois aciona `Ctrl+Z`
- **THEN** os vizinhos ortogonais e diagonais afetados atualizam seus bitmasks imediatamente ao apagar, e um único `Ctrl+Z` restaura os tiles apagados e os bitmasks anteriores dos vizinhos

##### Scenario: Ferramentas geométricas aplicam autotile em lote com undo único
- **WHEN** o usuário ativa o modo `Autotile`, seleciona um terreno de autotile e desenha um retângulo, círculo, triângulo ou polígono no canvas
- **THEN** toda a forma é rasterizada e conectada em lote (incluindo vizinhos adjacentes do mesmo terreno), o minimapa é sincronizado e um único `Ctrl+Z` reverte toda a operação
