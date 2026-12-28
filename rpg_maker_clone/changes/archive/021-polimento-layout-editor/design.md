# Design: 021-polimento-layout-editor

## Arquivos a Criar / Alterar
- `editor/icons.py` — Atualizar a paleta de cores padrão dos ícones gerados programaticamente via `QPainter` para usar cor clara de alto contraste no estado inativo/normal (ex.: `#D0D7DE`) e fornecer ícones dedicados (se ainda não existirem) para os 7 botões da barra compacta de camadas (5 camadas de tiles, camada de Eventos e camada de Colisão).
- `editor/tileset_palette.py` — Tornar `TilesetPalette` e `AutotilePalette` responsivas à largura disponível: desabilitar barra de rolagem horizontal (`Qt.ScrollBarPolicy.ScrollBarAlwaysOff`), recalcular dinamicamente o número de colunas (`display_cols = max(1, available_width // cell_size)`) no `resizeEvent` (e ao trocar o tileset/folha), recalcular o número de linhas e a altura mínima do widget de grade, e manter o mapeamento lógico `tile_id` desacoplado do layout visual de colunas (recorte do PNG continua usando as colunas reais da imagem, enquanto posicionamento/clique na paleta usa `display_cols`).
- `editor/collision_palette.py` — Verificar/alinhar o comportamento de largura e rolagem horizontal (`ScrollBarAlwaysOff` e wrap vertical) caso compartilhe o mesmo container da paleta na barra lateral esquerda, evitando expansão horizontal ao entrar no modo Colisão.
- `editor/layer_panel.py` — Evoluir o seletor de camadas para expor uma barra horizontal compacta com **7 botões de ícone** exclusivos (5 camadas de tiles + ícone de Eventos + ícone de Colisão), cada um com `QIcon` válido, `toolTip()` descritivo e estado visual ativo/destacado. Manter controles compactos para `visivel`, `opacidade` e `travada` da camada de tiles ativa (preservando o contrato de persistência em `map_data["camadas"]` e a sincronização com `canvas`, `minimap` e `event_inspector`).
- `editor/main_window.py` —
  1. Ajustar o estilo/QSS da barra de ferramentas superior (`QToolBar` / `QToolButton`) para garantir alto contraste dos ícones inativos (`#D0D7DE`) sobre o fundo escuro e destaque nítido no estado ativo (`checked`) e hover.
  2. Reposicionar o seletor de camadas (`layer_panel` / barra de 7 ícones) para ficar diretamente **acima** da paleta de tiles na barra lateral esquerda, conectando os 7 ícones à troca de camada ativa, Modo Eventos e Modo Editar Colisão (mantendo exclusividade mútua, limpeza de `canvas.selected_event_cell` ao sair de Eventos e sincronização com eventuais atalhos/ações existentes).
  3. Garantir que o container/seção do Inspetor de Eventos na barra lateral esquerda (não apenas o widget interno `EventInspector`) seja ocultado com `setVisible(False)` quando nenhum evento estiver selecionado — liberando 100% do espaço vertical no layout/splitter — e exibido com `setVisible(True)` apenas quando um evento for selecionado/criado na camada de Eventos.
- `editor/collapsible_section.py` — Ajustar apenas se necessário para que ocultar uma seção (`setVisible(False)`) em um `QSplitter` vertical não deixe cabeçalho residual ou altura mínima bloqueando o espaço livre.
- `tests/ui/test_layout_polish_ui.py` (novo) — Testes reais de UI com `pytest-qt` instanciando `EditorMainWindow()` para validar:
  - contraste dos ícones inativos na toolbar;
  - paleta responsiva (`TilesetPalette` e `AutotilePalette`) sem scrollbar horizontal ativa e recalculando colunas ao redimensionar o `QSplitter`/janela;
  - barra horizontal de 7 ícones posicionada acima da paleta de tiles com tooltips, destaque do ativo e troca funcional de camada/Eventos/Colisão;
  - inspetor de eventos (e sua seção) totalmente oculto quando nenhum evento está selecionado e visível ao selecionar/criar um evento na camada de Eventos.
- `tests/ui/test_redesign_barra_unica.py`, `tests/ui/test_tileset_palette_ui.py`, `tests/ui/test_collision_mode_ui.py`, `tests/ui/test_events_and_variables_ui.py` — Atualizar apenas pontos diretamente impactados pela nova especificação (ex.: nova posição do seletor de camadas acima da paleta ou ocultamento total da seção do inspetor), preservando todos os asserts de regressão sem enfraquecê-los.

## Decisões de Arquitetura e Comportamento
1. **Contraste de ícones na toolbar (`editor/icons.py`, `editor/main_window.py`):**
   - Usar cor padrão clara (ex.: `#D0D7DE`) nos traços/preenchimentos de ícones gerados via `QPainter` para estado normal/inativo, evitando cinzas escuros que se misturam ao tema escuro.
   - Manter destaque visual inequívoco para o estado `checked` / ativo (ex.: fundo/borda de acento no `QToolButton:checked` e/ou ícone em cor de destaque/branco `#FFFFFF`).
2. **Wrap vertical da paleta (`editor/tileset_palette.py`):**
   - `QScrollArea` da paleta de tileset e da folha de autotile configurada com `Qt.ScrollBarPolicy.ScrollBarAlwaysOff` na horizontal e `Qt.ScrollBarPolicy.ScrollBarAsNeeded` na vertical.
   - Ao receber `resizeEvent` (na paleta ou na viewport do `QScrollArea`), calcular `available_width` descontando margens/scrollbar vertical e derivar `display_cols = max(1, available_width // tile_display_size)`.
   - Recalcular `display_rows = math.ceil(tile_count / display_cols)` e ajustar o tamanho vertical do widget de conteúdo para `display_rows * tile_display_size`, mantendo a largura contida na viewport (`<= available_width`).
   - Desacoplar índice visual de índice do PNG: `tile_id` do item `i` continua mapeando para o recorte `(i % png_cols, i // png_cols)` na imagem fonte, enquanto sua posição desenhada e hit-test na paleta usam `(i % display_cols, i // display_cols)`.
3. **Barra compacta de 7 ícones acima dos tiles (`editor/layer_panel.py`, `editor/main_window.py`):**
   - Ordem dos 7 ícones em linha horizontal compacta logo acima da paleta de tiles: `[Camada 1, Camada 2, Camada 3, Camada 4, Camada 5, Eventos, Colisão]`.
   - Cada botão é checkable em um grupo mutuamente exclusivo (`QButtonGroup` com `setExclusive(True)`), exibe `QIcon` nítido e `toolTip()` descritivo (ex.: nome/profundidade da camada, "Camada de Eventos", "Camada de Colisão").
   - Clicar em um dos 5 ícones de camada seleciona a camada correspondente, sai do Modo Eventos e do Modo Colisão, limpa `canvas.selected_event_cell` e oculta o Inspetor de Eventos.
   - Clicar no ícone de Eventos ativa o Modo Eventos (desativando Modo Colisão).
   - Clicar no ícone de Colisão ativa o Modo Editar Colisão (desativando Modo Eventos, limpando seleção de evento e ocultando o Inspetor de Eventos, enquanto troca a paleta para a paleta de colisão).
   - Controles da camada de tiles ativa (`visivel`, `opacidade`, `travada`) permanecem acessíveis de forma compacta integrados ao `layer_panel` quando uma das 5 camadas está selecionada, persistindo em `map_data["camadas"]` e sincronizados com `canvas` e `minimap`.
4. **Ocultamento total do Inspetor de Eventos (`editor/main_window.py`, `editor/event_inspector.py`):**
   - Ocultar o widget wrapper/seção inteira (`setVisible(False)`) na inicialização e sempre que nenhum evento estiver selecionado (troca de camada, saída do Modo Eventos, clique em célula vazia, deleção de evento, troca de mapa).
   - Quando um evento for selecionado ou criado na camada de Eventos, chamar `setVisible(True)` na seção e no `EventInspector` e garantir altura útil visível no `QSplitter` vertical.

## Contratos e Schemas
- **Schemas afetados:** Nenhum. `schemas/` permanece inalterado.
- **Fronteiras de camada:** Apenas `editor/` e `tests/ui/` são tocados. `core/` e `runtime/` permanecem intactos e sem dependências gráficas (validado por `scripts/check_architecture.py`).

## Riscos e Regressão
- **Hit-test de clique na paleta após wrap:** Se o cálculo de clique ainda usar as colunas do PNG em vez das colunas visuais dinâmicas (`display_cols`), clicar em um tile selecionará o `tile_id` errado. Mitigação: centralizar `display_cols` em uma única propriedade/método usado tanto em `paintEvent` quanto em `mousePressEvent`, validando em teste de UI após redimensionamento.
- **Loop de `resizeEvent` com scrollbar vertical:** Aparecer/desaparecer a scrollbar vertical altera a largura da viewport e pode oscilar `display_cols` em larguras limítrofes. Mitigação: reservar largura fixa/histerese para a scrollbar vertical no cálculo de `available_width` e evitar redimensionamentos redundantes quando `display_cols` não mudar.
- **Testes existentes que assumem layout antigo:** Testes em `tests/ui/` (como `test_redesign_barra_unica.py` ou `test_editor_interface.py`) podem verificar a seção "Camadas" separada ou interagir com controles antigos do `layer_panel`. Mitigação: preservar a API pública esperada de sincronização (`layer_panel`, `map_data["camadas"]`) e alinhar apenas os testes que refletem requisitos explicitamente modificados no `spec_delta.md`.
- **Sincronização de estado:** Garantir que troca de mapa, redimensionamento e undo/redo continuem mantendo `canvas`, `minimap`, `layer_panel` e `event_inspector` sincronizados na mesma referência de `map_data`.
