# Proposal: 021-polimento-layout-editor

## Objetivo
Polir a usabilidade e o aproveitamento de espaço da interface do editor (`editor/`): melhorar a legibilidade dos ícones inativos na barra de ferramentas sobre o fundo escuro, tornar a paleta de tiles responsiva com quebra automática de colunas (rolagem apenas vertical), compactar o seletor de camadas em uma barra horizontal de 7 ícones posicionada logo acima da paleta de tiles e ocultar completamente o painel do Inspetor de Eventos (sem ocupar espaço vertical) enquanto nenhum evento estiver selecionado.

## Escopo
### O que entra
- **Contraste dos ícones inativos:** Atualizar a cor/contraste dos ícones inativos da barra de ferramentas superior (ex.: cinza claro `#D0D7DE`) sobre o fundo escuro, mantendo destaque visual nítido para a ferramenta/ação ativa.
- **Paleta de tiles responsiva (wrap vertical):** Fazer `TilesetPalette` e `AutotilePalette` recalcularem dinamicamente a quantidade de colunas exibidas conforme a largura atual da barra lateral esquerda (ao redimensionar a janela ou o `QSplitter`), quebrando os tiles para baixo com rolagem exclusivamente vertical (`ScrollBarAlwaysOff` na horizontal).
- **Barra compacta de 7 ícones acima da paleta de tiles:** Mover o seletor de camadas para imediatamente acima da paleta de tiles na barra lateral esquerda, exibindo uma barra horizontal compacta com **7 ícones** (5 camadas de tiles + camada de Eventos + camada de Colisão), com tooltips descritivos e destaque do item ativo, mantendo sincronização com visibilidade/opacidade/trava da camada ativa e com `canvas`, `minimap`, `layer_panel` e `event_inspector`.
- **Inspetor de eventos totalmente oculto quando ocioso:** Garantir que tanto o `EventInspector` quanto seu container/seção na barra lateral esquerda fiquem com `setVisible(False)` (ocupando zero espaço vertical) quando nenhum evento estiver selecionado, reaparecendo apenas quando um evento for selecionado ou criado na camada de Eventos.
- **Testes de UI reais (`tests/ui/`):** Cobertura com `pytest-qt` instanciando `EditorMainWindow()` para validar contraste dos ícones, responsividade da paleta, barra de 7 ícones acima dos tiles e ocultamento total do inspetor de eventos.

### O que fica fora
- Alterações em `core/`, `runtime/` ou `schemas/` (mudança estritamente de interface em `editor/` e testes em `tests/ui/`).
- Unificação da paleta de autotiles com tiles fixos ou mudanças no algoritmo de bitmask de autotile (planejadas para `022` e `023`).
- Alteração no formato JSON de mapas, camadas ou eventos.

## Critérios de Aceite (WHEN/THEN)
- **WHEN** o usuário abre o `EditorMainWindow` e observa a barra de ferramentas superior sobre o fundo escuro **THEN** todos os ícones inativos são renderizados em cor clara de alto contraste (ex.: `#D0D7DE`) e o ícone da ferramenta ativa apresenta destaque visual distinto.
- **WHEN** o usuário redimensiona o `QSplitter` horizontal ou a janela principal alterando a largura da barra lateral esquerda **THEN** `TilesetPalette` e `AutotilePalette` recalculam dinamicamente o número de colunas que cabem na largura disponível, quebram os tiles para baixo sem exibir barra de rolagem horizontal (`ScrollBarAlwaysOff`) e preservam o mapeamento correto de `tile_id` ao clicar em qualquer tile.
- **WHEN** o usuário abre o `EditorMainWindow` e observa a barra lateral esquerda **THEN** existe uma barra horizontal compacta com 7 ícones (5 camadas de tiles, Eventos e Colisão) posicionada acima da paleta de tiles, cada ícone com tooltip descritivo e destaque visual para o item ativo.
- **WHEN** o usuário clica em um dos 5 ícones de camada, no ícone de Eventos ou no ícone de Colisão na barra acima dos tiles **THEN** o editor ativa exclusivamente a camada ou modo correspondente, atualiza o destaque visual do ícone ativo e mantém `canvas`, `minimap`, `layer_panel` e `event_inspector` sincronizados.
- **WHEN** nenhum evento está selecionado (ao abrir o editor, ao clicar em célula vazia, ao deletar um evento ou ao trocar para uma camada de tiles/colisão) **THEN** o painel e a seção do Inspetor de Eventos ficam totalmente ocultos (`isVisible() == False`), sem ocupar espaço vertical na barra lateral esquerda.
- **WHEN** o usuário entra na camada de Eventos e seleciona ou cria um evento no canvas **THEN** o painel do Inspetor de Eventos torna-se visível (`isVisible() == True`) com os dados do evento carregados.
