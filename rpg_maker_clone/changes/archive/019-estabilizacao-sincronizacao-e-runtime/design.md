# Design: 019-estabilizacao-sincronizacao-e-runtime

## Arquivos a Criar / Alterar

### `core/`
- `core/autotile.py` — garantir que apenas tiles da folha dedicada (`tile_id >= AUTOTILE_ID_BASE`) disparem resolução/bitmask de autotile no fluxo padrão de pintura, impedindo fallback acidental de tiles comuns `0..31` para a faixa legada `TERRAIN_BASE_TILE_IDS`.
- `core/collision.py` — expor/garantir helper puro (ex.: verificação se uma célula de colisão é passável para spawn: `0`, `LVL_0` e códigos direcionais não totalmente bloqueados) reutilizável por `runtime/__main__.py` e `runtime/collision.py`.
- `core/map_data.py` — consolidar `DEFAULT_LAYER_SPECS` como fonte única de verdade para especificações padrão das 5 camadas.
- `core/tileset.py` — consolidar a resolução de caminhos relativos de PNG (`tileset_path`, `autotile_path`, `tileset_id`) usando `pathlib.Path` como fonte única reutilizada por `editor/` e `runtime/`.

### `runtime/`
- `runtime/__main__.py` — conectar `move_with_map_collision` (de `runtime/collision.py`) ao loop principal de movimentação do jogador e atualizar `_find_spawn_position` para aceitar qualquer célula passável segundo `core/collision.py` (não apenas `== 0`).
- `runtime/tileset.py` — reutilizar o resolvedor centralizado de caminhos relativos de PNG em `core/tileset.py` (removendo lógica duplicada).

### `editor/`
- `editor/main_window.py` —
  - Garantir referência/estado sincronizado entre `self.maps[self.active_map_id]`, `canvas.map_data`, `minimap`, `layer_panel` e `event_inspector` (especialmente em `switch_active_map()`, `configure_map()`, redimensionamento e carregamento).
  - Isolar/limpar `canvas.history` em `switch_active_map()`.
  - Invocar `event_inspector.flush_pending_edits()` antes de trocar de mapa, redimensionar ou abrir/aplicar `configure_map()`.
  - Preservar `tileset_path` e `autotile_path` ao sair do modo `Editar Colisão`, em `_reload_tileset_if_needed()` e em `load_tileset_file()`.
  - Limpar `canvas.selected_event_cell` ao trocar de camada ou sair do Modo Eventos.
  - Unificar ações/diálogos legados redundantes de redimensionamento/configuração com `MapConfigDialog` (ou remover duplicação mantendo atalho/compatibilidade consistente) e reutilizar `DEFAULT_LAYER_SPECS` e resolução de caminhos PNG de `core/`.
- `editor/map_canvas.py` —
  - Garantir limpeza de `selected_event_cell` ao desativar o modo de eventos ou trocar de camada.
  - Garantir que, com `Autotile` ligado e tile selecionado `< AUTOTILE_ID_BASE` (ex.: `0..31`), a pintura aplique o tile comum sem acionar `TERRAIN_BASE_TILE_IDS` nem corromper vizinhos.
  - Reutilizar a resolução consolidada de caminhos relativos de PNG em `core/tileset.py`.
- `editor/tileset_palette.py` — reutilizar o resolvedor consolidado de caminhos relativos de PNG em `core/tileset.py` e preservar o estado da paleta temática ao alternar para/de `Editar Colisão`.
- `editor/minimap.py` — reutilizar o resolvedor consolidado de caminhos relativos de PNG em `core/tileset.py` (se duplicado) e manter sincronização com `canvas.map_data`.
- `editor/layer_panel.py` — reutilizar `DEFAULT_LAYER_SPECS` de `core/map_data.py` (se duplicado).
- `editor/map_config_dialog.py` — consolidar uso como ponto único de configuração de nome, dimensões, `tileset_path` e `autotile_path`, garantindo que não sobrescreva caminhos válidos indevidamente.

### `tests/`
- `tests/unit/test_autotile_vertical.py` (alterar) — cobrir proteção contra fallback legado de autotile quando `tile_id` está em `0..31`.
- `tests/unit/test_directional_collision.py` (alterar) — cobrir helper de célula passável para spawn (`0`, `LVL_0`, direcionais passáveis vs `1` e `LVL_BLK`).
- `tests/unit/test_tileset.py` (alterar) — cobrir resolução consolidada de caminhos relativos de PNG em `core/tileset.py`.
- `tests/integration/test_directional_collision_runtime.py` (alterar) — cobrir integração real via `runtime/__main__.py` (`move_with_map_collision` conectado e `_find_spawn_position` aceitando células passáveis direcionais/`LVL_0`).
- `tests/ui/test_map_tree_ui.py` (alterar) — cobrir sincronização `self.maps[self.active_map_id]` vs `canvas.map_data` ao abrir `configure_map`, limpeza/isolamento de `canvas.history` em `switch_active_map()` e `flush_pending_edits()` antes de trocar/reconfigurar/redimensionar.
- `tests/ui/test_collision_palette_ui.py` (alterar) — cobrir preservação de `tileset_path` e `autotile_path` ao sair do modo `Editar Colisão`, em undo/redo (`_reload_tileset_if_needed`) e em `load_tileset_file()`.
- `tests/ui/test_event_context_menu.py` (alterar) — cobrir limpeza de `canvas.selected_event_cell` ao trocar de camada ou sair do Modo Eventos, garantindo que `Delete` não remova evento oculto.
- `tests/ui/test_resize_map_ui.py` (alterar, se necessário) — validar unificação com `MapConfigDialog` e sincronização entre `canvas`, `minimap`, `layer_panel` e `event_inspector`.

## Contratos e Schemas
- **Schemas afetados em `schemas/`:** nenhum. Todos os arquivos JSON de mapa, projeto e variáveis continuam obedecendo integralmente a `schemas/map.schema.json`, `schemas/project.schema.json` e `schemas/variables.schema.json` em UTF-8.
- **Fronteiras de camada:**
  - `core/` continua importando apenas biblioteca padrão (`pathlib`, etc.) e `jsonschema`, sem `PySide6` nem `pygame`.
  - `runtime/` importa apenas `core/` e `pygame`.
  - `editor/` importa `core/` e `PySide6`, acionando `runtime/` somente via subprocesso.

## Decisões Técnicas por Eixo
1. **Sincronização do mapa ativo:** manter uma única instância de dicionário para o mapa ativo compartilhada entre `self.maps[self.active_map_id]`, `canvas.map_data`, `minimap`, `layer_panel` e `event_inspector` (atualizando in-place quando houver redimensionamento/reconfiguração). Em `switch_active_map()`, executar `event_inspector.flush_pending_edits()` antes de trocar o mapa ativo e limpar/isolar `canvas.history` para o novo mapa.
2. **Preservação de `tileset_path` e `autotile_path`:** tratar `tileset_path` e `autotile_path` como metadados explícitos do mapa que só mudam por ação intencional do usuário (ex.: `MapConfigDialog` ou seleção explícita de arquivo). Sair de `Editar Colisão`, executar `_reload_tileset_if_needed()` (undo/redo) ou recarregar em `load_tileset_file()` deve apenas reler/renderizar o caminho vigente sem sobrescrever o metadado temático do mapa com o padrão.
3. **Limpeza de seleção de evento:** sempre que o usuário trocar de camada ou desativar o Modo Eventos, limpar `canvas.selected_event_cell = None` (após `flush_pending_edits()` se aplicável) e ocultar o `EventInspector`, garantindo que o handler da tecla `Delete` nunca atue sobre uma seleção residual invisível.
4. **Colisão direcional e spawn no runtime:** em `runtime/__main__.py`, delegar a resolução de movimento ao `move_with_map_collision` de `runtime/collision.py` em vez de colisão binária simples. Em `_find_spawn_position`, consultar o helper puro de `core/collision.py` para aceitar células livres (`0`), `LVL_0` e células com máscara direcional que não sejam bloqueio total (`1` / `LVL_BLK`).
5. **Proteção do autotile legado:** diferenciar estritamente `tile_id >= AUTOTILE_ID_BASE` (folha de autotile vertical) de `0 <= tile_id < AUTOTILE_ID_BASE` (tiles comuns). Quando o modo `Autotile` estiver ligado e o tile selecionado for comum (`0..31`), pintar como tile comum sem invocar o mapeamento legado `TERRAIN_BASE_TILE_IDS`.
6. **Consolidação de dívida técnica:** manter `DEFAULT_LAYER_SPECS` definido apenas em `core/map_data.py` e a resolução de caminhos relativos de PNG apenas em `core/tileset.py` (usando `pathlib.Path`), eliminando cópias espalhadas em `editor/` e `runtime/`. Unificar fluxos legados redundantes de configuração/redimensionamento no editor com `MapConfigDialog` sem quebrar testes existentes ou atalhos esperados.

## Riscos e Regressão
- **Referências dessincronizadas após redimensionamento ou undo/redo:** atualizar `map_data` sempre in-place ou propagar explicitamente a referência para `self.maps[self.active_map_id]`, `canvas`, `minimap`, `layer_panel` e `event_inspector`; validar nos testes de UI que todos apontam para o mesmo estado.
- **Quebra de testes legados de autotile ou redimensionamento:** verificar `tests/unit/test_autotile.py` e `tests/ui/test_resize_map_ui.py` antes de remover qualquer ação/diálogo legado; não apagar nem enfraquecer `assert` existente sem respaldo explícito na spec.
- **Compatibilidade de caminhos no Windows:** usar exclusivamente `pathlib.Path` na resolução de caminhos relativos de PNG para evitar divergências de separador (`/` vs `\`) entre `core/`, `editor/` e `runtime/`.
- **Desempenho do loop fixo:** `move_with_map_collision` já opera em tempo constante sobre células adjacentes à AABB do jogador, sem impacto negativo no timestep fixo em modo headless ou interativo.
