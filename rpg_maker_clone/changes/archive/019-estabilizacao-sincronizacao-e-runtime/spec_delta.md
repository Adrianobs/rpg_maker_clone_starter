# Spec Delta: 019-estabilizacao-sincronizacao-e-runtime

---

## Capacidade: `core_dados` (`specs/capacidades/core_dados/spec.md`)

### MODIFIED Requirement: Endereçamento e bitmask de autotile isolado por terreno
O sistema MUST separar estritamente os índices de autotile (`tile_id >= AUTOTILE_ID_BASE`) dos tiles comuns (`0 <= tile_id < AUTOTILE_ID_BASE`) e calcular o bitmask cardinal (`0..15`) considerando exclusivamente vizinhos pertencentes ao mesmo bloco vertical de terreno (`terrain_index`), sem conectar terrenos diferentes nem tiles comuns. Tiles comuns na faixa `0..31` MUST NOT acionar fallback para a faixa legada `TERRAIN_BASE_TILE_IDS` durante pintura em modo autotile.

#### Scenario: Tile comum 0..31 não cai na faixa legada de autotile
- **WHEN** o modo de autotile está ativo e o `tile_id` selecionado está na faixa de tiles comuns (`0 <= tile_id < AUTOTILE_ID_BASE`, incluindo `0..31`)
- **THEN** o sistema não converte o tile para `TERRAIN_BASE_TILE_IDS`, não recalcula bitmask sobre vizinhos comuns e mantém o `tile_id` comum intacto

### MODIFIED Requirement: Codificação e decodificação de colisão direcional
O sistema MUST fornecer em `core/collision.py` constantes e funções puras para codificar, decodificar, consultar bloqueios direcionais (`cima`, `baixo`, `esquerda`, `direita`), níveis (`LVL 0`, `LVL 1`, `LVL BLK`) e identificar se uma célula de colisão é passável para spawn (aceitando `0`, `LVL 0` e células direcionais não totalmente bloqueadas, e rejeitando `1` e `LVL BLK`).

#### Scenario: Identificação de célula passável para spawn
- **WHEN** uma célula contém `0`, `LVL 0` ou um código direcional parcial (ex.: `FLAG_DIRECTIONAL | BLOCK_UP`)
- **THEN** a função pura de verificação de passabilidade em `core/collision.py` retorna `True`

#### Scenario: Rejeição de célula bloqueada total para spawn
- **WHEN** uma célula contém `1` (bloqueio total legado) ou `LVL BLK`
- **THEN** a função pura de verificação de passabilidade em `core/collision.py` retorna `False`

### MODIFIED Requirement: Persistência de mapa com 5 camadas
O sistema MUST manter `DEFAULT_LAYER_SPECS` consolidado como fonte única de verdade em `core/map_data.py` e centralizar a resolução de caminhos relativos de PNG (`tileset_path`, `autotile_path`, `tileset_id`) em `core/tileset.py` utilizando `pathlib.Path`.

#### Scenario: Resolução consistente de caminhos relativos de PNG
- **WHEN** um caminho relativo ou absoluto de tileset/autotile PNG é resolvido via `core/tileset.py`
- **THEN** o caminho retornado é um `pathlib.Path` consistente reutilizável igualmente por `editor/` e `runtime/`

---

## Capacidade: `editor_interface` (`specs/capacidades/editor_interface/spec.md`)

### MODIFIED Requirement: Navegação e criação de mapas e submapas na árvore
O sistema MUST manter `self.maps[self.active_map_id]` permanentemente sincronizado na mesma referência/estado de `canvas.map_data`, `minimap`, `layer_panel` e `event_inspector`. Ao executar `switch_active_map()`, o editor MUST invocar `event_inspector.flush_pending_edits()` antes da troca e isolar/limpar `canvas.history` para o mapa ativo.

#### Scenario: Edições no mapa ativo são preservadas ao abrir configurar mapa
- **WHEN** o usuário pinta tiles ou edita eventos no mapa ativo e abre `configure_map`
- **THEN** `self.maps[self.active_map_id]` reflete exatamente o mesmo estado de `canvas.map_data` e nenhuma edição é perdida ao confirmar ou cancelar o diálogo

#### Scenario: Histórico de desfazer/refazer isolado ao trocar de mapa
- **WHEN** o usuário edita o mapa A, alterna para o mapa B via `switch_active_map()` e aciona desfazer (`Ctrl+Z`)
- **THEN** `canvas.history` foi limpo/isolado na troca de mapa e a ação de desfazer não altera o mapa B nem corrompe o mapa A

#### Scenario: Flush de edições pendentes no EventInspector antes de trocar, redimensionar ou reconfigurar mapa
- **WHEN** o usuário altera um campo de evento no `EventInspector` (sem confirmar manualmente) e aciona troca de mapa, redimensionamento ou `configure_map`
- **THEN** `event_inspector.flush_pending_edits()` é invocado antes da operação e as alterações do evento permanecem salvas no mapa correspondente

### MODIFIED Requirement: Troca automática de tileset temático por imagem PNG ao trocar mapa
O sistema MUST preservar integralmente `tileset_path` e `autotile_path` configurados no mapa ativo ao sair do modo `Editar Colisão`, ao executar `_reload_tileset_if_needed()` (durante undo/redo) e ao executar `load_tileset_file()`.

#### Scenario: Sair do modo Editar Colisão preserva tileset_path temático
- **WHEN** o mapa ativo possui um `tileset_path` temático (diferente do padrão) e o usuário ativa e depois desativa o modo **Editar Colisão**
- **THEN** `map_data["tileset_path"]` e `map_data["autotile_path"]` permanecem inalterados e a paleta restaura a imagem temática correta

#### Scenario: Undo/redo não sobrescreve tileset_path temático
- **WHEN** o mapa ativo possui `tileset_path` temático e o usuário executa desfazer/refazer acionando `_reload_tileset_if_needed()`
- **THEN** `map_data["tileset_path"]` e `map_data["autotile_path"]` permanecem preservados

#### Scenario: Recarregar tileset via load_tileset_file preserva metadados configurados
- **WHEN** `load_tileset_file()` recarrega o tileset do mapa ativo com `tileset_path` temático configurado
- **THEN** `map_data["tileset_path"]` e `map_data["autotile_path"]` não são sobrescritos por valores padrão

### MODIFIED Requirement: Deleção de evento por tecla Delete e menu de contexto
O sistema MUST limpar `canvas.selected_event_cell` imediatamente ao trocar de camada ou ao sair do Modo Eventos, impedindo que pressionar a tecla `Delete` fora do Modo Eventos remova um evento que não está mais selecionado ou visível.

#### Scenario: Tecla Delete não deleta evento oculto após sair do Modo Eventos
- **WHEN** o usuário seleciona um evento no Modo Eventos, sai do Modo Eventos (ou seleciona outra camada de tiles) e pressiona `Delete`
- **THEN** `canvas.selected_event_cell` é `None` e o evento anteriormente selecionado permanece intacto em `map_data["eventos"]`

### MODIFIED Requirement: Modo opcional de autotile ao pintar
O sistema MUST aplicar a lógica de autotile exclusivamente quando o tile selecionado pertencer à folha de autotile (`tile_id >= AUTOTILE_ID_BASE`). Quando o modo `Autotile` estiver ligado e um tile comum (`0..31`) estiver selecionado, o canvas MUST pintar o tile comum diretamente sem cair na faixa legada `TERRAIN_BASE_TILE_IDS`.

#### Scenario: Autotile ligado com tile comum 0..31 não corrompe tileset comum
- **WHEN** o usuário ativa o modo `Autotile`, seleciona um tile comum na faixa `0..31` e pinta no canvas ao lado de outros tiles comuns
- **THEN** apenas a célula pintada recebe o tile comum selecionado e nenhum tile vizinho é alterado por bitmask legado

### MODIFIED Requirement: Menu de contexto e diálogo de configuração por mapa
O sistema MUST consolidar a configuração de dimensões, nome, tileset e autotile do mapa em torno de `MapConfigDialog`, eliminando diálogos/ações legados redundantes ou mantendo um ponto único coerente que preserve sincronização entre `canvas`, `minimap`, `layer_panel` e `event_inspector`.

#### Scenario: Reconfiguração unificada mantém todos os painéis sincronizados
- **WHEN** o usuário altera dimensões ou tileset do mapa ativo pelo fluxo unificado de `MapConfigDialog`
- **THEN** `self.maps[self.active_map_id]`, `canvas`, `minimap`, `layer_panel` e `event_inspector` refletem a mesma referência e estado atualizado

---

## Capacidade: `runtime_navegacao` (`specs/capacidades/runtime_navegacao/spec.md`)

### MODIFIED Requirement: Ponto de entrada executável via módulo CLI (`python -m runtime`)
O sistema MUST utilizar `move_with_map_collision` no loop principal de `runtime/__main__.py` para aplicar colisão contínua e direcional real durante a navegação do jogador, e `_find_spawn_position` MUST aceitar qualquer célula passável (`0`, `LVL 0` e células com máscara direcional não totalmente bloqueadas), rejeitando apenas células de bloqueio total (`1` ou `LVL BLK`).

#### Scenario: Colisão direcional aplicada no runtime CLI
- **WHEN** `runtime/__main__.py` executa com um mapa contendo células com colisão direcional (`16..31`) ou níveis (`LVL 1`, `LVL BLK`)
- **THEN** o movimento do jogador é resolvido via `move_with_map_collision`, bloqueando passagens nas direções proibidas e permitindo nas direções liberadas

#### Scenario: Spawn do jogador aceita células passáveis além de 0
- **WHEN** `_find_spawn_position` busca uma posição inicial em um mapa onde as primeiras células disponíveis possuem `LVL 0` ou máscara direcional passável (e células bloqueadas possuem `1` ou `LVL BLK`)
- **THEN** o spawn é posicionado em uma célula passável válida sem falhar por exigir estritamente `== 0`
