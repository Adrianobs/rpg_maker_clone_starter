# Design Técnico: 015-arvore-de-mapas-e-tilesets-tematicos

## Arquitetura e Estratégia

### 1. Contratos (`schemas/`)
- **`schemas/map.schema.json`**:
  - Manter `tileset_id` obrigatório para compatibilidade total com mapas antigos.
  - Adicionar propriedades opcionais:
    - `tileset_path` (`string`): caminho relativo ou absoluto para a imagem PNG do tileset deste mapa.
    - `autotile_id` (`string`): identificador lógico opcional da folha de autotile associada ao mapa.
    - `autotile_path` (`string`): caminho relativo ou absoluto opcional da imagem PNG da folha de autotile.
    - `parent_id` (`string` ou `null`): identificador opcional do mapa pai (conveniência para metadados no próprio mapa).
- **`schemas/project.schema.json`**:
  - Manter todos os campos obrigatórios atuais (`nome`, `versao`, `mapa_inicial`, `tamanho_tile_padrao`).
  - Adicionar propriedade opcional `mapas` (array de objetos `{ id, nome, parent_id, arquivo }`), onde `parent_id` é `string` ou `null`, garantindo compatibilidade retroativa com projetos antigos sem `mapas`.

### 2. Camada de Dados (`core/`)
- **`core/map_data.py`**:
  - Estender `create_empty_map` (ou equivalente) com parâmetros opcionais `tileset_id="tileset_padrao"`, `tileset_path=None`, `autotile_id=None`, `autotile_path=None`, `parent_id=None`.
  - Garantir que `resize_map` preserve esses metadados ao redimensionar.
- **`core/project_data.py`** (novo ou atualização):
  - Gerenciar a estrutura hierárquica de mapas em memória e em JSON UTF-8 (`pathlib.Path`, `encoding="utf-8"`):
    - `create_project(...)` inicializa com lista `mapas` contendo o mapa inicial (`parent_id=None`).
    - `add_map_entry(project_data, map_id, nome, parent_id=None, arquivo=None)` valida duplicidade e existência de `parent_id`.
    - `update_map_entry(project_data, map_id, nome=None, parent_id=None)` atualiza metadados do nó.
    - `remove_map_entry(project_data, map_id)` impede remover quando restar apenas 1 mapa (levanta `ValueError`) e trata submapas (promovendo filhos ao `parent_id` do removido ou removendo em cascata conforme contrato — definido como remoção em cascata somente quando sobrar >= 1 mapa, ou promoção segura de filhos se for o único raiz).
    - `validate_project(project_data)` valida contra `schemas/project.schema.json`.
  - Sem qualquer import de `PySide6` ou `pygame`.

### 3. Interface do Editor (`editor/`)
- **`editor/map_tree_panel.py`** (novo widget):
  - Baseado em `QTreeWidget` com coluna única exibindo o nome dos mapas e `Qt.UserRole` armazenando o `map_id`.
  - Sinais:
    - `map_selected(str)`: emitido ao selecionar outro mapa na árvore.
    - `new_map_requested(object)`: emitido ao pedir novo mapa raiz (`None`) ou submapa (`parent_id`).
    - `configure_map_requested(str)`: emitido ao escolher "Configurar mapa".
    - `delete_map_requested(str)`: emitido ao escolher "Deletar mapa".
  - Menu de contexto (`customContextMenuRequested`):
    - **Novo mapa** (raiz)
    - **Novo submapa** (filho do item clicado)
    - **Configurar mapa**
    - **Deletar mapa** (desabilitado se houver apenas 1 mapa na árvore)
  - Método público `set_maps(map_entries, active_map_id)` para reconstruir/sincronizar a árvore preservando expansão e seleção.
- **`editor/map_config_dialog.py`** (novo diálogo):
  - `QDialog` com campos:
    - Nome do mapa (`QLineEdit`)
    - Largura e Altura (`QSpinBox`, mínimo 1)
    - Caminho/arquivo do Tileset PNG (`QLineEdit` + botão `QFileDialog` filtrando `*.png`)
    - Caminho/arquivo da Folha de Autotile PNG opcional (`QLineEdit` + botão `QFileDialog` filtrando `*.png`)
  - Retorna os valores validados em método/propriedade pública ao aceitar.
- **`editor/main_window.py`**:
  - Integrar `MapTreePanel` na seção colapsável "Árvore de Mapas" já existente na barra lateral esquerda (logo abaixo da Paleta de Tileset, usando `collapsible_section.py` / `QSplitter` vertical da `014`).
  - Manter um dicionário `self.maps: dict[str, dict]` e `self.project_data: dict` (ou sincronizar com o disco/sessão atual) com o mapa ativo em `self.map_data`.
  - Ao selecionar outro mapa na árvore:
    - Sincronizar edições pendentes do `event_inspector`.
    - Trocar `self.map_data` para o mapa selecionado.
    - Recarregar a paleta de tileset e o canvas com o `tileset_path` / `tileset_id` daquele mapa (com fallback seguro se o PNG não existir).
    - Sincronizar `canvas`, `minimap`, `layer_panel` e `event_inspector` (ocultando o inspetor se nenhum evento estiver selecionado).
  - Ao confirmar **Configurar mapa**:
    - Atualizar `nome`, `largura`/`altura` (via `resize_map` se mudarem), `tileset_path`/`tileset_id` e `autotile_path`/`autotile_id`.
    - Atualizar o nó correspondente no `MapTreePanel` e recarregar paleta/canvas/minimapa/painel de camadas/inspetor.

### 4. Fallback de Tileset PNG
- Se `tileset_path` estiver definido e existir em disco, carregar esse PNG.
- Caso contrário, tentar resolver `tileset_id` em `assets/tilesets/<tileset_id>.png`.
- Se nenhum arquivo existir ou o carregamento falhar, não lançar exceção não tratada e exibir fallback visual seguro na paleta e no canvas.

## Arquivos Exatos a Tocar
- `schemas/map.schema.json`
- `schemas/project.schema.json`
- `core/map_data.py`
- `core/project_data.py` (novo)
- `editor/map_tree_panel.py` (novo)
- `editor/map_config_dialog.py` (novo)
- `editor/main_window.py`
- `tests/unit/test_project_and_map_tree.py` (novo)
- `tests/ui/test_map_tree_ui.py` (novo)
