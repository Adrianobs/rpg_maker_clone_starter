# Tarefas: 015-arvore-de-mapas-e-tilesets-tematicos

## 1. Schemas e Core (`schemas/` e `core/`)
- [ ] Atualizar `schemas/map.schema.json` adicionando campos opcionais `tileset_path`, `autotile_id`, `autotile_path` e `parent_id`, mantendo compatibilidade retroativa.
- [ ] Atualizar `schemas/project.schema.json` adicionando campo opcional `mapas` (array de `{ id, nome, parent_id, arquivo }`), mantendo compatibilidade retroativa.
- [ ] Atualizar `core/map_data.py` para suportar os metadados opcionais na criação e preservá-los em `resize_map`.
- [ ] Criar `core/project_data.py` com operações puras de criação, validação, adição, atualização e remoção de nós da árvore de mapas (sem imports de UI).
- [ ] Executar `<PYTHON_VENV> scripts/verify_all.py`.

## 2. Widgets da Árvore e Configuração (`editor/`)
- [ ] Criar `editor/map_tree_panel.py` (`QTreeWidget` com sinais e menu de contexto: Novo mapa, Novo submapa, Configurar mapa, Deletar mapa).
- [ ] Criar `editor/map_config_dialog.py` (`QDialog` para nome, largura, altura, imagem PNG de tileset e folha de autotile opcional).
- [ ] Integrar `MapTreePanel` em `editor/main_window.py` dentro da seção colapsável "Árvore de Mapas" na barra lateral esquerda.
- [ ] Implementar troca de mapa ativo no `EditorMainWindow` recarregando paleta de tileset PNG (com fallback seguro), `canvas`, `minimap`, `layer_panel` e `event_inspector`.
- [ ] Implementar handlers de Novo mapa, Novo submapa, Configurar mapa e Deletar mapa (bloqueando exclusão do único mapa).
- [ ] Executar `<PYTHON_VENV> scripts/verify_all.py`.

## 3. Testes (`tests/`)
- [ ] Criar `tests/unit/test_project_and_map_tree.py` validando schemas, compatibilidade retroativa, hierarquia pai/filho, proteção contra deletar único mapa e preservação de tileset/autotile em `resize_map`.
- [ ] Criar `tests/ui/test_map_tree_ui.py` com `pytest-qt` instanciando `EditorMainWindow()`: criar submapa, abrir diálogo de configuração via menu de contexto, alterar nome/tamanho/tileset, trocar mapa na árvore e validar sincronização de `canvas`, `minimap`, `layer_panel` e `event_inspector`.
- [ ] Executar `<PYTHON_VENV> scripts/verify_all.py` e garantir zero erros em arquitetura, linter e testes.
