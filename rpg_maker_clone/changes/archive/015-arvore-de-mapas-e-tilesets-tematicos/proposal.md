# Proposta: 015-arvore-de-mapas-e-tilesets-tematicos

## Contexto e Motivação
Atualmente, o editor trabalha com um único mapa ativo por vez, com `tileset_id` definido de forma fixa/global e sem hierarquia entre mapas (macro e micro regiões). À medida que um projeto cresce, manter todos os cenários em um único tileset gigante e sem organização em árvore dificulta a edição.

Na mudança `014-redesign-interface-barra-unica`, a barra lateral esquerda já foi consolidada com `QSplitter` vertical e seções colapsáveis (`collapsible_section.py`), incluindo o espaço reservado para a Árvore de Mapas logo abaixo da Paleta de Tileset.

## Objetivo
Implementar a árvore hierárquica de mapas (macro/micro regiões), o menu de contexto por mapa para configuração individual (nome, largura/altura, tileset PNG e folha de autotile) e a troca dinâmica de tilesets temáticos por imagem PNG ao alternar o mapa ativo na árvore.

## Escopo
1. **Contrato (`schemas/` e `core/`):**
   - Atualizar `schemas/map.schema.json` (mantendo compatibilidade retroativa) para suportar opcionalmente `tileset_path` / `autotile_id` / `autotile_path` (além do `tileset_id` existente).
   - Atualizar `schemas/project.schema.json` (mantendo compatibilidade retroativa) para persistir a lista/hierarquia de mapas (ex.: `mapas` com `id`, `nome`, `parent_id`, `arquivo`).
   - Criar/estender helpers puros em `core/` para gerenciar a árvore de mapas (adicionar, buscar, remover com proteção contra apagar o único mapa, validar ciclos/pais inexistentes) e metadados de tileset/autotile por mapa.
2. **Árvore hierárquica de mapas (`editor/`):**
   - Substituir o placeholder de Árvore de Mapas na barra lateral esquerda (logo abaixo da paleta de tiles, dentro da seção colapsável/redimensionável existente) por um widget de árvore (`QTreeWidget`).
   - Permitir criar/selecionar mapas e submapas (macro e micro regiões), trocando o mapa ativo no canvas ao selecionar outro nó.
3. **Menu de contexto nos mapas (botão direito):**
   - Exibir menu de contexto ao clicar com o botão direito em um item da árvore com:
     - **Novo mapa / Novo submapa**
     - **Configurar mapa** (diálogo com nome, largura/altura, imagem PNG de tileset e folha de autotile associada)
     - **Deletar mapa** (impedindo exclusão se for o único mapa existente)
4. **Tilesets temáticos por imagem PNG:**
   - Ao trocar o mapa ativo na árvore (ou alterar o tileset na configuração do mapa), recarregar automaticamente a paleta de tileset e o canvas com o PNG associado àquele mapa, mantendo fallback visual seguro caso o arquivo não exista.
5. **Testes:**
   - Unitários em `tests/unit/` validando schemas, hierarquia de mapas e persistência de tileset/autotile por mapa.
   - Testes reais de UI em `tests/ui/` com `pytest-qt` instanciando `EditorMainWindow()`.

## Fora de Escopo
- Novo formato de autotile infinito 64x64 (fica para `018-padrao-64x64-autotile-infinito-e-assets`).
- Alterações em `runtime/` além do necessário (esta mudança foca em `schemas/`, `core/`, `editor/` e `tests/`).
- Menu de contexto de eventos no canvas (fica para `016-ux-eventos-context-menu`).
