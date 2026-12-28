# Delta de Especificação: 015-arvore-de-mapas-e-tilesets-tematicos

## Capacidade: `core_dados`

### ADDED Requirements

#### Requirement: Metadados de tileset e autotile por mapa
O sistema MUST permitir associar opcionalmente `tileset_path`, `autotile_id`, `autotile_path` e `parent_id` a cada mapa em `schemas/map.schema.json` e `core/map_data.py`, mantendo compatibilidade retroativa com mapas antigos que contenham apenas `tileset_id`.

##### Scenario: Mapa antigo sem campos opcionais continua válido
- **WHEN** um mapa legado contendo apenas os campos obrigatórios (`id`, `nome`, `largura`, `altura`, `tamanho_tile`, `tileset_id`, `camadas`, `eventos`) é validado
- **THEN** o mapa é aceito por `schemas/map.schema.json`

##### Scenario: Mapa com tileset e autotile próprios é preservado ao redimensionar
- **WHEN** um mapa com `tileset_path` e `autotile_path` definidos é redimensionado via `resize_map`
- **THEN** o mapa retornado mantém `tileset_path`, `autotile_path` e `autotile_id` intactos e continua válido no schema

#### Requirement: Hierarquia de mapas no projeto
O sistema MUST persistir a relação macro/micro região (mapas filhos dentro de mapas pais) em `schemas/project.schema.json` (campo opcional `mapas` com `id`, `nome`, `parent_id`, `arquivo`) e fornecer operações puras em `core/project_data.py` para adicionar, atualizar e remover mapas com validação.

##### Scenario: Adicionar mapa raiz e submapa
- **WHEN** um mapa raiz (`parent_id=None`) e um submapa (`parent_id=id_do_pai`) são adicionados ao projeto
- **THEN** o projeto permanece válido contra `schemas/project.schema.json` e preserva a relação pai/filho ao salvar e recarregar em UTF-8

##### Scenario: Impedir remoção do único mapa do projeto
- **WHEN** o usuário tenta remover o único mapa existente em `core/project_data.py`
- **THEN** o sistema levanta `ValueError` e mantém o mapa intacto

---

## Capacidade: `editor_interface`

### MODIFIED Requirements

#### Requirement: Janela principal redimensionável para monitores wide e ultrawide
O sistema MUST exibir na barra lateral esquerda, logo abaixo da Paleta de Tileset e dentro da seção colapsável com divisória redimensionável (`collapsible_section.py` / `QSplitter`), o widget real de **Árvore de Mapas** (`QTreeWidget`), sem barra lateral direita.

##### Scenario: Árvore de mapas visível e colapsável na barra lateral esquerda
- **WHEN** o usuário abre o `EditorMainWindow`
- **THEN** a seção "Árvore de Mapas" contém o `QTreeWidget` logo abaixo da paleta de tiles, podendo ser redimensionada pelo splitter vertical e minimizada/expandida pelo cabeçalho

### ADDED Requirements

#### Requirement: Navegação e criação de mapas e submapas na árvore
O sistema MUST permitir criar mapas raiz e submapas (macro e micro regiões) e trocar o mapa ativo no canvas ao selecionar outro nó na árvore de mapas, mantendo `canvas`, `minimap`, `layer_panel` e `event_inspector` sincronizados na nova referência do mapa ativo.

##### Scenario: Criar submapa e alternar mapa ativo
- **WHEN** o usuário cria um submapa abaixo do mapa inicial na árvore e seleciona esse submapa
- **THEN** o submapa aparece como filho do mapa inicial na árvore, o canvas/minimap/layer_panel passam a exibir o novo mapa ativo e o inspetor de eventos é ocultado se não houver evento selecionado

#### Requirement: Menu de contexto e diálogo de configuração por mapa
O sistema MUST exibir um menu de contexto ao clicar com o botão direito em um mapa na árvore com as opções **Novo mapa**, **Novo submapa**, **Configurar mapa** e **Deletar mapa** (impedindo deletar o único mapa existente). A opção **Configurar mapa** MUST abrir um diálogo para editar **nome**, **largura/altura**, **imagem PNG do tileset** e **folha de autotile** opcional.

##### Scenario: Configurar nome, dimensões e tileset via diálogo
- **WHEN** o usuário abre "Configurar mapa" pelo menu de contexto, altera nome, largura/altura e caminho do tileset PNG e confirma
- **THEN** o mapa ativo é atualizado (redimensionado se necessário), o rótulo na árvore reflete o novo nome e a paleta/canvas/minimap refletem as novas dimensões e o novo tileset

##### Scenario: Proteção ao tentar deletar o único mapa
- **WHEN** existe apenas um mapa na árvore e o usuário abre o menu de contexto
- **THEN** a ação "Deletar mapa" está desabilitada e o mapa permanece na árvore

#### Requirement: Troca automática de tileset temático por imagem PNG ao trocar mapa
O sistema MUST recarregar automaticamente a paleta de tileset e o canvas com a imagem PNG associada ao mapa selecionado na árvore, mantendo fallback visual seguro caso o arquivo PNG não exista.

##### Scenario: Trocar para mapa com PNG inexistente não quebra o editor
- **WHEN** o usuário seleciona ou configura um mapa apontando para um arquivo PNG inexistente
- **THEN** o editor não lança exceção não tratada e exibe fallback visual seguro na paleta e no canvas
