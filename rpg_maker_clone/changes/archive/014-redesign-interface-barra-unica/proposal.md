# Proposal: 014-redesign-interface-barra-unica

## Objetivo
Redesenhar a interface do editor para um layout mais limpo, compacto e eficiente: substituir os botões de texto longo da barra de ferramentas superior por ícones vetoriais com tooltips, remover a barra lateral direita consolidando `LayerPanel`, `MinimapWidget` e `EventInspector` na barra lateral esquerda com divisórias redimensionáveis e seções colapsáveis, e tornar o inspetor de eventos contextual (visível apenas quando um evento estiver selecionado).

## Escopo
### Entra nesta mudança
- **Toolbar com ícones:** Substituir botões de texto longo das ferramentas de edição (pincel, borracha, balde, retângulo, círculo, triângulo, polígono, seleção, desfazer/refazer, grade, autotile, etc.) por `QIcon` gerados programaticamente via `QPainter` / `QStyle` (sem depender de arquivos externos faltantes) e tooltips descritivos.
- **Remoção da barra lateral direita:** Consolidar `LayerPanel`, `MinimapWidget` e `EventInspector` (Inspetor de Propriedades) dentro da **barra lateral esquerda**, deixando o `QSplitter` horizontal principal apenas com barra esquerda + canvas central.
- **Divisórias redimensionáveis e minimizáveis:** Organizar a barra lateral esquerda com `QSplitter` vertical e seções colapsáveis (cabeçalho com botão de minimizar/expandir) para Paleta de Tileset, espaço/placeholder para Árvore de Mapas, Camadas (`LayerPanel`), Minimapa (`MinimapWidget`) e Inspetor de Eventos (`EventInspector`).
- **Inspetor de eventos contextual:** Exibir as propriedades do evento (ID, sprite, posição, direção, rota de movimento, páginas condicionais) apenas quando um evento estiver selecionado; ao trocar de camada ou clicar em um tile vazio, ocultar o inspetor automaticamente.
- **Testes de UI:** Adicionar/atualizar testes automatizados em `tests/ui/` com `pytest-qt` instanciando `EditorMainWindow()` para cobrir toolbar com ícones/tooltips, ausência de barra direita, consolidação e colapso/expansão dos painéis na barra esquerda e visibilidade contextual do `EventInspector`.

### Fica fora desta mudança
- Implementação da árvore hierárquica de mapas real e tilesets temáticos (escopo de `015-arvore-de-mapas-e-tilesets-tematicos`).
- Alteração de lógica em `core/` ou `runtime/` (esta mudança é puramente de interface em `editor/`).
- Criação explícita de eventos via duplo clique / menu de contexto (escopo de `016-ux-eventos-context-menu`).
- Padronização para 64×64 ou paleta de colisão direcional (escopos de `017` e `018`).

## Critérios de Aceite (WHEN/THEN)
- **WHEN** o usuário abre o `EditorMainWindow` **THEN** a barra de ferramentas exibe ícones (`not action.icon().isNull()`) e tooltips descritivos para as ferramentas de edição e ações de desfazer/refazer.
- **WHEN** o usuário inspeciona o layout horizontal principal do editor **THEN** não existe barra lateral direita e o canvas central ocupa toda a área à direita da barra lateral esquerda.
- **WHEN** o usuário utiliza os controles de colapso/expansão na barra lateral esquerda **THEN** cada seção (Paleta de Tileset, placeholder de Árvore de Mapas, Camadas, Minimapa e Inspetor) pode ser minimizada e expandida individualmente sem quebrar o layout.
- **WHEN** o usuário redimensiona as divisórias verticais (`QSplitter`) da barra lateral esquerda **THEN** as alturas relativas entre as seções são atualizadas sem colapsar permanentemente o restante da barra.
- **WHEN** nenhum evento está selecionado (início, clique em tile vazio ou troca de camada) **THEN** o `EventInspector` fica oculto automaticamente.
- **WHEN** o usuário seleciona um evento no mapa **THEN** o `EventInspector` torna-se visível e exibe os dados daquele evento.
