# Proposal: 019-estabilizacao-sincronizacao-e-runtime

## Objetivo
Estabilizar a sincronização de estado entre os painéis do editor e os mapas ativos, proteger metadados de tileset/autotile temáticos e o fluxo de seleção de eventos, conectar a colisão direcional real no ponto de entrada do runtime (`runtime/__main__.py`), eliminar corrupção causada pela faixa legada de autotile com tiles comuns (`0..31`) e consolidar dívida técnica recorrente em `core/`, `editor/` e `runtime/`.

## Escopo
### Entra nesta mudança
- **Sincronização do mapa ativo no editor:** manter `self.maps[self.active_map_id]` sempre sincronizado (mesma referência/estado) com `canvas.map_data`, `minimap`, `layer_panel` e `event_inspector`; limpar/isolar `canvas.history` em `switch_active_map()`; invocar `event_inspector.flush_pending_edits()` antes de trocar, redimensionar ou reconfigurar mapas.
- **Preservação de `tileset_path` e `autotile_path`:** impedir sobrescrita indevida de `tileset_path` e `autotile_path` temáticos ao sair do modo `Editar Colisão`, em `_reload_tileset_if_needed()` (undo/redo) e em `load_tileset_file()`.
- **Limpeza de seleção de evento:** limpar `canvas.selected_event_cell` ao trocar de camada ou sair do Modo Eventos para impedir deleção de evento oculto pela tecla `Delete`.
- **Colisão direcional real no runtime:** integrar `move_with_map_collision` em `runtime/__main__.py` e atualizar `_find_spawn_position` para considerar células passáveis (`0`, `LVL_0` e direcionais passáveis), não apenas `== 0`.
- **Segurança no autotile legado:** impedir que o modo `Autotile` ativo com um tile comum (`0..31`, abaixo de `AUTOTILE_ID_BASE`) caia na faixa legada `TERRAIN_BASE_TILE_IDS` e corrompa o tileset comum.
- **Limpeza de dívida técnica:** unificar fluxos/diálogos legados redundantes de configuração/redimensionamento com `MapConfigDialog` (ou remover ações redundantes preservando a UX de árvore de mapas) e consolidar duplicações de `DEFAULT_LAYER_SPECS` e de resolução de caminhos relativos de PNG em `core/`.

### Fica explicitamente fora
- Alterações de contrato nos JSON Schemas em `schemas/` (nenhum campo novo ou quebra de compatibilidade retroativa).
- Novas ferramentas de desenho, novos comandos de evento no-code ou geração de novos assets PNG.
- Alterações no modelo de loop fixo ou na normalização de movimento em 8 direções do `runtime/`.

## Critérios de Aceite (WHEN/THEN)
- **WHEN** o usuário edita tiles ou eventos no mapa ativo e abre `configure_map` (ou altera propriedades do mapa) **THEN** `self.maps[self.active_map_id]` e `canvas.map_data` mantêm todas as edições sincronizadas sem perda de dados.
- **WHEN** o usuário realiza edições em um mapa, troca para outro mapa via `switch_active_map()` e aciona desfazer (`Ctrl+Z`) **THEN** o histórico isolado/limpo não reverte nem corrompe o mapa recém-ativado nem o mapa anterior.
- **WHEN** o usuário possui edições pendentes no `EventInspector` e troca de mapa, redimensiona ou reconfigura o mapa **THEN** `event_inspector.flush_pending_edits()` persiste as alterações no mapa de origem antes da transição.
- **WHEN** o usuário sai do modo `Editar Colisão`, executa undo/redo (`_reload_tileset_if_needed()`) ou recarrega tileset via `load_tileset_file()` em um mapa com `tileset_path` e `autotile_path` temáticos **THEN** os campos `tileset_path` e `autotile_path` do mapa permanecem preservados.
- **WHEN** o usuário seleciona um evento no Modo Eventos, sai do Modo Eventos (ou troca de camada) e pressiona `Delete` **THEN** `canvas.selected_event_cell` já foi limpo e nenhum evento oculto é removido.
- **WHEN** o runtime executa via `runtime/__main__.py` sobre um mapa contendo códigos de colisão direcional (`16..31`) e níveis (`LVL 0`, `LVL 1`, `LVL BLK`) **THEN** o jogador movimenta-se respeitando `move_with_map_collision` e `_find_spawn_position` posiciona o spawn em qualquer célula passável (incluindo `0`, `LVL 0` e direcionais passáveis).
- **WHEN** o modo `Autotile` está ativado e o usuário pinta com um tile comum `0..31` selecionado **THEN** o editor pinta o tile comum sem aplicar bitmask legado (`TERRAIN_BASE_TILE_IDS`) nem alterar tiles vizinhos do tileset comum.
- **WHEN** `DEFAULT_LAYER_SPECS` e a resolução de caminhos relativos de PNG são usados por `core/`, `editor/` e `runtime/` **THEN** ambos consomem uma única fonte de verdade em `core/` sem duplicação e mantendo todas as fronteiras de importação intactas.
