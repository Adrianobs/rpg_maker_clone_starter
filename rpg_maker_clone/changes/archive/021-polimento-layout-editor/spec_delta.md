# Spec Delta: 021-polimento-layout-editor

Alvo: `specs/capacidades/editor_interface/spec.md`

## MODIFIED Requirements

### Requirement: Barra de ferramentas superior com ícones e tooltips
O sistema MUST exibir na barra de ferramentas superior (`QToolBar`) ícones limpos (`QIcon` gerados programaticamente via `QPainter` ou `QStyle`, sem depender de arquivos externos faltantes) e tooltips descritivos para as ferramentas de edição (pincel, borracha, balde, retângulo, círculo, triângulo, polígono, seleção) e ações de histórico (desfazer/refazer), substituindo botões de texto longo. Os ícones em estado inativo MUST utilizar cor clara de alto contraste (ex.: `#D0D7DE`) para legibilidade sobre o fundo escuro, mantendo destaque visual distinto para o ícone da ferramenta ativa.

#### Scenario: Ferramentas com ícones e tooltips válidos na toolbar
- **WHEN** o usuário abre o `EditorMainWindow` e inspeciona a barra de ferramentas superior
- **THEN** cada ferramenta de edição e ação de desfazer/refazer possui `QIcon` não nulo e tooltip descritivo não vazio

#### Scenario: Contraste dos ícones inativos e destaque do ícone ativo
- **WHEN** o usuário abre o `EditorMainWindow` sobre o tema escuro e alterna entre ferramentas na barra superior
- **THEN** os ícones inativos são desenhados com cor clara de alto contraste legível sobre o fundo escuro e o botão da ferramenta ativa apresenta destaque visual distinto

### Requirement: Seletor das 5 camadas com controles de edição
O sistema MUST posicionar o seletor de camadas diretamente acima da paleta de tiles na barra lateral esquerda, apresentando uma barra horizontal compacta com **7 ícones** mutuamente exclusivos: as **5 camadas de tiles**, a **camada de Eventos** e a **camada de Colisão**, cada um com tooltip descritivo e destaque visual para o item ativo. Para as 5 camadas de tiles, o sistema MUST continuar permitindo controlar visibilidade, opacidade e trava de edição, persistindo imediatamente `visivel`, `opacidade` e `travada` em `map_data["camadas"]` e mantendo `canvas`, `minimap`, `layer_panel` e `event_inspector` sincronizados.

#### Scenario: Barra de 7 ícones posicionada acima da paleta de tiles com tooltips
- **WHEN** o usuário abre o `EditorMainWindow`
- **THEN** a barra horizontal compacta com 7 ícones (5 camadas + Eventos + Colisão) está posicionada acima da paleta de tiles na barra lateral esquerda, todos os 7 ícones possuem tooltips descritivos e o item inicial ativo está visualmente destacado

#### Scenario: Troca de camada e modos pelos 7 ícones
- **WHEN** o usuário clica no ícone de uma das 5 camadas, depois no ícone de Eventos e depois no ícone de Colisão
- **THEN** o editor ativa exclusivamente a camada ou modo clicado, atualiza o destaque do ícone ativo, limpa `canvas.selected_event_cell` ao sair de Eventos e mantém `canvas`, `minimap`, `layer_panel` e `event_inspector` sincronizados

#### Scenario: Bloqueio de edição em camada travada
- **WHEN** o usuário ativa a trava de edição em uma camada e tenta desenhar no canvas
- **THEN** nenhuma célula da camada travada é alterada

### Requirement: Inspetor visual de evento e editor no-code de páginas
O sistema MUST oferecer um inspetor visual com sprite, posição inicial (restrita aos limites do mapa e protegida contra sobrescrita de célula já ocupada por outro evento), direção, rota de movimento manual, páginas condicionais e construtor visual de comandos no-code em JSON, **permanecendo totalmente oculto e colapsado (`setVisible(False)`, sem ocupar espaço vertical na barra lateral esquerda, incluindo seu container/seção) enquanto nenhum evento estiver selecionado**, voltando a aparecer apenas quando um evento for selecionado ou criado na camada de Eventos e sincronizando edições pendentes antes de salvar ou iniciar o teste rápido.

#### Scenario: Painel do inspetor totalmente oculto sem evento selecionado
- **WHEN** o usuário abre o `EditorMainWindow` ou desseleciona um evento (clicando em célula vazia, deletando o evento ou trocando para uma camada de tiles/colisão)
- **THEN** tanto o `EventInspector` quanto seu container/seção na barra lateral esquerda ficam com `isVisible() == False`, não ocupando espaço vertical na barra lateral

#### Scenario: Exibição contextual ao selecionar evento
- **WHEN** o usuário está na camada de Eventos e seleciona um evento existente ou cria um evento no canvas
- **THEN** o container/seção e o `EventInspector` tornam-se visíveis (`isVisible() == True`) com os dados do evento selecionado carregados

#### Scenario: Edição de comando no-code em JSON
- **WHEN** o usuário adiciona um comando visual de alteração de variável em uma página do evento
- **THEN** a lista de comandos JSON da página contém o comando estruturado sem código textual livre

#### Scenario: Salvar alterações em evento existente sem duplicar
- **WHEN** o usuário edita propriedades, páginas condicionais ou comandos de um evento selecionado no inspetor e confirma o salvamento
- **THEN** o evento existente na lista `eventos` do mapa é atualizado in-place com os novos valores, a quantidade total de eventos na mesma posição permanece 1 e o formato permanece compatível com `core/` e `runtime/`

### Requirement: Paleta de tileset vertical baseada em PNG com rolagem
O sistema MUST exibir na paleta do editor (`TilesetPalette` e `AutotilePalette`) os recortes reais do PNG carregado em uma grade responsiva que calcula dinamicamente quantas colunas de tiles cabem na largura atual da barra lateral esquerda (ao abrir e ao redimensionar o `QSplitter` ou a janela), quebrando os tiles para baixo com rolagem exclusivamente vertical (`ScrollBarAlwaysOff` na horizontal, nunca expandindo horizontalmente), mantendo o mapeamento correto de `tile_id` para cada tile exibido.

#### Scenario: Paleta responsiva sem rolagem horizontal ao redimensionar
- **WHEN** o usuário redimensiona a largura da barra lateral esquerda via `QSplitter` ou redimensionamento da janela
- **THEN** `TilesetPalette` e `AutotilePalette` mantêm a barra de rolagem horizontal desabilitada (`ScrollBarAlwaysOff`), recalculam dinamicamente o número de colunas conforme a largura disponível e quebram os tiles para baixo preservando a seleção correta de `tile_id`

#### Scenario: Carregamento e exibição de tileset PNG válido
- **WHEN** o editor carrega um mapa cujo `tileset_id` aponta para um PNG válido com dimensões múltiplas de `tamanho_tile`
- **THEN** a paleta exibe os recortes fatiados por índice (`col = tile_id % png_cols`, `row = tile_id // png_cols`) organizados nas colunas dinâmicas atuais com rolagem vertical e permite selecionar qualquer tile válido

#### Scenario: Fallback seguro quando o PNG não existe
- **WHEN** o arquivo PNG referente ao `tileset_id` não existe ou falha ao carregar
- **THEN** o editor não lança exceção não tratada e exibe um fallback visual seguro na paleta e no canvas
