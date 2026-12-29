# Especificação Viva: Interface do Editor

## Requirements

### Requirement: Janela principal redimensionável para monitores wide e ultrawide
O sistema MUST exibir na barra lateral esquerda, logo abaixo da Paleta de Tileset e dentro da seção colapsável com divisória redimensionável (`collapsible_section.py` / `QSplitter`), o widget real de **Árvore de Mapas** (`QTreeWidget`), sem barra lateral direita.

#### Scenario: Árvore de mapas visível e colapsável na barra lateral esquerda
- **WHEN** o usuário abre o `EditorMainWindow`
- **THEN** a seção "Árvore de Mapas" contém o `QTreeWidget` logo abaixo da paleta de tiles, podendo ser redimensionada pelo splitter vertical e minimizada/expandida pelo cabeçalho

#### Scenario: Redimensionamento de divisores e ausência de barra lateral direita
- **WHEN** o usuário abre o `EditorMainWindow` e redimensiona o `QSplitter` horizontal entre a barra lateral esquerda e o canvas central
- **THEN** não existe barra lateral direita e as larguras da barra esquerda e do canvas são atualizadas sem colapsar ou quebrar o layout da janela

#### Scenario: Minimizar e expandir seções da barra lateral esquerda
- **WHEN** o usuário clica no cabeçalho colapsável de uma seção da barra lateral esquerda (Paleta de Tileset, Árvore de Mapas, Camadas, Minimapa ou Inspetor)
- **THEN** o conteúdo dessa seção é ocultado ao minimizar e exibido novamente ao expandir, sem afetar o estado das demais seções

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

### Requirement: Canvas integrado às ferramentas geométricas e desfazer/refazer
O sistema MUST permitir desenhar no canvas usando as ferramentas de `core/drawing_tools.py` (lápis/pincel com pintura por clique ou arraste contínuo agrupado em uma única operação de histórico, borracha com remoção por clique, arraste contínuo agrupado em uma única operação de histórico e apagamento em retângulo com `Shift` + arraste com pré-visualização dinâmica, balde, retângulo e círculo com pré-visualização dinâmica durante o arraste, triângulo por 3 cliques e polígono livre com pré-visualização) e suportar desfazer e refazer.

#### Scenario: Desenho com pré-visualização e desfazer/refazer
- **WHEN** o usuário clica com uma ferramenta ativa no canvas e aciona desfazer
- **THEN** as células alteradas pela operação são revertidas ao estado anterior e restauradas ao acionar refazer

#### Scenario: Pintura contínua por arraste com pincel agrupada no histórico
- **WHEN** o usuário pressiona o botão esquerdo do mouse com a ferramenta pincel/lápis ativa, arrasta sobre múltiplas células de uma camada desbloqueada e solta o botão
- **THEN** todas as células percorridas recebem o tile selecionado, um único desfazer reverte todo o traço ao estado anterior e um único refazer restaura todo o traço

#### Scenario: Bloqueio de pincel por arraste em camada travada
- **WHEN** o usuário ativa a trava de edição em uma camada, pressiona o botão esquerdo e arrasta com o pincel sobre o canvas
- **THEN** nenhuma célula da camada travada é alterada e nenhuma operação é registrada no histórico

#### Scenario: Pré-visualização dinâmica de retângulo durante o arraste
- **WHEN** o usuário seleciona a ferramenta retângulo, pressiona o botão esquerdo em uma célula inicial e move o mouse para outra célula sem soltar
- **THEN** o canvas exibe a pré-visualização dinâmica do retângulo seguindo o padrão visual de triângulo e polígono sem alterar ainda a camada ativa, e confirma a forma em uma única operação de histórico ao soltar o botão

#### Scenario: Pré-visualização dinâmica de círculo durante o arraste
- **WHEN** o usuário seleciona a ferramenta círculo, pressiona o botão esquerdo em uma célula inicial e move o mouse para outra célula sem soltar
- **THEN** o canvas exibe a pré-visualização dinâmica do círculo seguindo o padrão visual de triângulo e polígono sem alterar ainda a camada ativa, e confirma a forma em uma única operação de histórico ao soltar o botão

#### Scenario: Remoção contínua por arraste com borracha agrupada no histórico
- **WHEN** o usuário pressiona o botão esquerdo do mouse com a ferramenta borracha ativa, arrasta sobre múltiplas células de uma camada desbloqueada (inclusive passando por células repetidas) e solta o botão
- **THEN** todas as células percorridas são apagadas uma única vez, um único desfazer reverte todo o traço ao estado anterior e um único refazer restaura a remoção de todo o traço

#### Scenario: Bloqueio de borracha por arraste em camada travada
- **WHEN** o usuário ativa a trava de edição em uma camada, pressiona o botão esquerdo e arrasta com a borracha sobre o canvas (com ou sem `Shift`)
- **THEN** nenhuma célula da camada travada é alterada e nenhuma operação é registrada no histórico

#### Scenario: Pré-visualização dinâmica e apagamento em retângulo com Shift + borracha
- **WHEN** o usuário seleciona a ferramenta borracha, segura `Shift`, pressiona o botão esquerdo em uma célula inicial e move o mouse para outra célula sem soltar
- **THEN** o canvas exibe um preview/contorno retangular dinâmico sem alterar ainda a camada ativa, e ao soltar o botão esquerdo apaga todos os tiles da camada ativa dentro desse retângulo em uma única operação no histórico de desfazer/refazer

### Requirement: Limpeza de estado de arraste e preview da borracha
O sistema MUST limpar imediatamente o estado de arraste contínuo e o preview retangular da borracha ao trocar de ferramenta, trocar de camada ou entrar em modo de eventos ou colisão.

#### Scenario: Troca de ferramenta ou camada durante preview da borracha
- **WHEN** o usuário possui um estado de arraste ou preview retangular ativo na borracha e troca de ferramenta, troca de camada ou entra em modo de eventos/colisão
- **THEN** o preview é removido, o arraste é cancelado e nenhuma célula é apagada indevidamente

### Requirement: Modo de edição de eventos sobreposto ao mapa
O sistema MUST permitir alternar para um modo de edição de eventos sobreposto às camadas do mapa no editor, selecionando eventos existentes com clique simples sem alterar os tiles das camadas. Um clique simples em célula vazia MUST apenas limpar a seleção atual e ocultar o `EventInspector`, sem criar evento. Um novo evento MUST ser criado apenas por **duplo clique** em célula vazia ou pelo menu de contexto (**botão direito → Novo Evento**).

#### Scenario: Clique simples em célula vazia não cria evento
- **WHEN** o usuário ativa o modo de eventos e faz um clique simples com o botão esquerdo em uma célula vazia do canvas
- **THEN** nenhum novo evento é criado, a seleção atual é limpa e o `EventInspector` é ocultado

#### Scenario: Criação de evento por duplo clique em célula vazia
- **WHEN** o usuário ativa o modo de eventos e dá um duplo clique com o botão esquerdo em uma célula vazia do canvas
- **THEN** um novo evento com ID único é criado naquela coordenada, selecionado e o `EventInspector` torna-se visível com seus dados carregados

#### Scenario: Seleção e reabertura de evento existente
- **WHEN** o usuário ativa o modo de eventos e clica com o botão esquerdo em uma célula que já possui um evento
- **THEN** o evento existente é selecionado (sem criar duplicata) e seus dados atuais são carregados no `EventInspector`

### Requirement: Deleção de evento por tecla Delete e menu de contexto
O sistema MUST permitir deletar o evento selecionado no modo de eventos pressionando a tecla `Delete` (quando o foco estiver no canvas/janela principal e não em um campo de texto editável do inspetor) ou selecionando **Deletar** no menu de contexto do evento. O sistema MUST limpar `canvas.selected_event_cell` imediatamente ao trocar de camada ou ao sair do Modo Eventos, impedindo que pressionar a tecla `Delete` fora do Modo Eventos remova um evento que não está mais selecionado ou visível.

#### Scenario: Tecla Delete não deleta evento oculto após sair do Modo Eventos
- **WHEN** o usuário seleciona um evento no Modo Eventos, sai do Modo Eventos (ou seleciona outra camada de tiles) e pressiona `Delete`
- **THEN** `canvas.selected_event_cell` é `None` e o evento anteriormente selecionado permanece intacto em `map_data["eventos"]`

#### Scenario: Deleção via tecla Delete
- **WHEN** o usuário está no modo de eventos com um evento selecionado, o foco não está em um campo de texto do inspetor e pressiona `Delete`
- **THEN** o evento é removido de `map_data["eventos"]`, a seleção é limpa e o `EventInspector` é ocultado

#### Scenario: Tecla Delete não interfere em campos de texto do inspetor
- **WHEN** o usuário está editando texto dentro de um campo do `EventInspector` e pressiona `Delete`
- **THEN** o evento selecionado não é removido

#### Scenario: Deleção via menu de contexto
- **WHEN** o usuário clica com o botão direito sobre um evento existente no modo de eventos e escolhe **Deletar**
- **THEN** o evento é removido de `map_data["eventos"]`, a seleção é limpa e o `EventInspector` é ocultado

### Requirement: Menu de contexto em evento existente
O sistema MUST exibir um menu de contexto ao clicar com o botão direito sobre um evento existente no modo de eventos contendo as opções **Editar**, **Copiar**, **Duplicar** e **Deletar**, sem acionar o conta-gotas de tiles.

#### Scenario: Editar evento pelo menu de contexto
- **WHEN** o usuário clica com o botão direito sobre um evento existente e escolhe **Editar**
- **THEN** o evento é selecionado e o `EventInspector` permanece visível e focado com seus dados carregados

#### Scenario: Copiar evento pelo menu de contexto
- **WHEN** o usuário clica com o botão direito sobre um evento existente e escolhe **Copiar**
- **THEN** uma cópia profunda do evento é armazenada no clipboard interno do editor

#### Scenario: Duplicar evento pelo menu de contexto
- **WHEN** o usuário clica com o botão direito sobre um evento existente e escolhe **Duplicar**
- **THEN** uma cópia profunda do evento é criada com um novo ID único na primeira célula adjacente livre (direita, abaixo, esquerda, acima; ou primeira célula livre do mapa se todas adjacentes estiverem ocupadas), e o novo evento é selecionado no `EventInspector`

### Requirement: Menu de contexto em célula vazia no modo de eventos
O sistema MUST exibir um menu de contexto ao clicar com o botão direito em uma célula vazia no modo de eventos contendo as opções **Novo Evento** e **Colar** (habilitada apenas quando houver um evento copiado no clipboard interno), sem acionar o conta-gotas de tiles.

#### Scenario: Novo Evento pelo menu de contexto em célula vazia
- **WHEN** o usuário clica com o botão direito em uma célula vazia no modo de eventos e escolhe **Novo Evento**
- **THEN** um novo evento com ID único é criado na posição clicada, selecionado e exibido no `EventInspector`

#### Scenario: Colar evento desabilitado com clipboard vazio
- **WHEN** não há evento copiado no clipboard interno e o usuário abre o menu de contexto em uma célula vazia
- **THEN** a ação **Colar** está desabilitada

#### Scenario: Colar evento em célula vazia com novo ID único
- **WHEN** existe um evento copiado no clipboard interno e o usuário clica com o botão direito em uma célula vazia e escolhe **Colar**
- **THEN** uma cópia profunda do evento copiado é criada na posição clicada com um novo ID único, selecionada e exibida no `EventInspector`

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

### Requirement: Gerenciamento global de variáveis tipadas
O sistema MUST fornecer interface para criar, nomear, tipar e filtrar variáveis globais integrando com `core/variables.py`.

#### Scenario: Criação e filtragem de variáveis por tipo
- **WHEN** o usuário cria uma variável tipada no gerenciador e aplica um filtro por tipo
- **THEN** apenas as variáveis compatíveis com o filtro são exibidas

### Requirement: Modo de teste rápido em subprocesso isolado
O sistema MUST permitir acionar o teste rápido no `editor/`, salvando o mapa e as variáveis atuais em JSON UTF-8 e iniciando `runtime/` em subprocesso isolado.

#### Scenario: Disparo do teste rápido a partir do editor
- **WHEN** o usuário aciona a ação **Teste Rápido** na barra de ferramentas
- **THEN** o mapa e as variáveis atuais são salvos em JSON UTF-8 e o runtime é iniciado em subprocesso isolado apontando para os arquivos salvos

### Requirement: Ação e diálogo para redimensionar o mapa ativo
O sistema MUST oferecer uma opção/diálogo "Redimensionar Mapa" na janela principal do editor permitindo ao usuário informar nova largura e altura (inteiros >= 1). Ao confirmar, o editor MUST aplicar o redimensionamento via `core/map_data.py`, atualizar `map_data` in-place (preservando referências), sincronizar geometria/rolagem do canvas, minimapa, painel de camadas e inspetor de eventos, e registrar a operação no `UndoRedoStack` para suporte a `Ctrl+Z` e `Ctrl+Y`.

#### Scenario: Confirmar redimensionamento no editor
- **WHEN** o usuário aciona "Redimensionar Mapa", informa nova largura e altura válidas e confirma o diálogo
- **THEN** o mapa ativo assume as novas dimensões e o canvas do editor é atualizado preservando os tiles existentes

#### Scenario: Cancelar redimensionamento no editor
- **WHEN** o usuário abre o diálogo "Redimensionar Mapa" e cancela a ação
- **THEN** as dimensões do mapa ativo e o canvas permanecem inalterados

### Requirement: Paleta de tileset vertical baseada em PNG com rolagem
O sistema MUST exibir na barra lateral esquerda uma **paleta unificada** contínua combinando autotiles e tiles fixos em uma única grade responsiva com rolagem exclusivamente vertical (`ScrollBarAlwaysOff` na horizontal, nunca expandindo horizontalmente), calculando dinamicamente quantas colunas de tiles cabem na largura atual da barra lateral esquerda (ao abrir e ao redimensionar o `QSplitter` ou a janela). A paleta MUST exibir primeiro **1 ícone representante por terreno de autotile** (sem listar os 16/47 blocos internos repetidos do bitmask), emitindo `tile_id >= AUTOTILE_ID_BASE` ao clicar, e logo abaixo os **tiles fixos** (`0..N`) emitindo o ID comum ao clicar.

#### Scenario: Paleta unificada exibe 1 representante por terreno seguido dos tiles fixos
- **WHEN** o usuário abre o `EditorMainWindow` com `autotile_padrao.png` e `tileset_padrao.png` carregados
- **THEN** a paleta unificada exibe exatamente 1 ícone por terreno de autotile no topo (sem repetir as 16/47 variantes do bitmask) e logo abaixo exibe os tiles fixos da folha de tileset, mantendo `horizontalScrollBarPolicy == ScrollBarAlwaysOff`

#### Scenario: Clique em representante de autotile emite tile_id >= AUTOTILE_ID_BASE
- **WHEN** o usuário clica em um ícone representante de terreno de autotile na paleta unificada
- **THEN** o sinal de seleção emite um `tile_id >= AUTOTILE_ID_BASE` correspondente àquele terreno (`get_terrain_index(tile_id) == terrain_index`)

#### Scenario: Clique em tile fixo emite ID comum
- **WHEN** o usuário clica em um tile fixo na seção inferior da paleta unificada
- **THEN** o sinal de seleção emite o `tile_id` comum (`0 <= tile_id < AUTOTILE_ID_BASE`)

#### Scenario: Paleta responsiva sem rolagem horizontal ao redimensionar
- **WHEN** o usuário redimensiona a largura da barra lateral esquerda via `QSplitter` ou redimensionamento da janela
- **THEN** a paleta unificada mantém a barra de rolagem horizontal desabilitada (`ScrollBarAlwaysOff`), recalcula dinamicamente o número de colunas conforme a largura disponível e quebra os tiles para baixo preservando a seleção correta de `tile_id`

#### Scenario: Carregamento e exibição de tileset PNG válido
- **WHEN** o editor carrega um mapa cujo `tileset_id` aponta para um PNG válido com dimensões múltiplas de `tamanho_tile`
- **THEN** a paleta exibe os recortes fatiados por índice (`col = tile_id % png_cols`, `row = tile_id // png_cols`) organizados nas colunas dinâmicas atuais com rolagem vertical e permite selecionar qualquer tile válido

#### Scenario: Fallback seguro quando o PNG não existe
- **WHEN** o arquivo PNG referente ao `tileset_id` não existe ou falha ao carregar
- **THEN** o editor não lança exceção não tratada e exibe um fallback visual seguro na paleta e no canvas

### Requirement: Renderização de tiles reais no canvas do editor
O sistema MUST desenhar os tiles das 5 camadas no canvas do editor usando os recortes reais do PNG carregado, respeitando a visibilidade e a opacidade de cada camada.

#### Scenario: Pintura com tile real do PNG no canvas
- **WHEN** o usuário seleciona um tile na paleta PNG e pinta em uma camada visível e desbloqueada
- **THEN** o canvas exibe o recorte real correspondente àquele `tile_id` na célula pintada

### Requirement: Modo de edição visual de colisão no editor
O sistema MUST oferecer uma ação/modo **Editar Colisão** (mutuamente exclusiva com **Modo Eventos**) que substitui a paleta de tileset na barra lateral esquerda por uma **paleta dedicada de colisão direcional** gerada programaticamente (`QPainter`/`QPixmap`), exibindo ícones para livre, bloqueio total, combinações nas 4 direções e níveis (`LVL 0`, `LVL 1`, `LVL BLK`). Ao desativar o modo, o editor MUST restaurar automaticamente a paleta de tileset do mapa ativo. O `MapCanvas` MUST renderizar o overlay visual direcional/nível correspondente sobre as células editadas.

#### Scenario: Alternar paleta ao entrar e sair do modo Editar Colisão
- **WHEN** o usuário ativa **Editar Colisão** na toolbar de `EditorMainWindow`
- **THEN** a paleta na barra lateral esquerda passa a exibir os ícones direcionais e de níveis de colisão; ao desativar o modo, a paleta de tileset do mapa ativo é restaurada automaticamente

#### Scenario: Selecionar e pintar tile direcional no canvas
- **WHEN** o usuário está em **Editar Colisão**, seleciona um ícone direcional na paleta e clica em uma célula do canvas
- **THEN** apenas `map_data["colisao"]` recebe o código direcional selecionado, `map_data["camadas"]` permanece inalterado e o overlay do canvas exibe a representação direcional correspondente

### Requirement: Conta-gotas (Eyedropper) no canvas
O sistema MUST permitir copiar o tile sob o cursor no canvas usando clique com o botão direito ou `Alt + clique` esquerdo, selecionando automaticamente esse `tile_id` no pincel/paleta, com fallback para a primeira camada visível não vazia.

### Requirement: Zoom e Pan no canvas
O sistema MUST suportar zoom via `Ctrl + roda do mouse` com limites seguros de escala e navegação (pan) arrastando com o botão do meio do mouse ou `Espaço + arraste`.

### Requirement: Grade alternável, seleção retangular e atalhos de teclado
O sistema MUST oferecer a ferramenta **Seleção** para cópia e colagem retangular multicamada e os atalhos de teclado no editor (`G` para grade, `B` para pincel, `E` para borracha, `F` para balde, `Ctrl+C` para copiar região, `Ctrl+V` para colar região, `Ctrl+Z` para desfazer e `Ctrl+Y` para refazer), sem interceptar teclas simples durante digitação em campos de texto.

### Requirement: Minimapa / Visão geral do mapa
O sistema MUST exibir um minimapa com a visão geral das camadas visíveis do mapa inteiro e um retângulo indicando a área realmente visível da viewport do `QScrollArea` combinada ao zoom e pan do canvas.

### Requirement: Modo opcional de autotile ao pintar
O sistema MUST permitir selecionar terrenos de autotile diretamente na seção superior da **paleta unificada** (sem exigir uma paleta separada), operando em **32×32** com transparência RGBA. Ao clicar em um representante de terreno (`tile_id >= AUTOTILE_ID_BASE`), a lógica de bitmask 8-vizinhos isolado por terreno continua sendo aplicada em cliques, arrastes, ferramentas geométricas em lote (`rectangle`, `circle`, `triangle`, `polygon`), **balde (flood fill) em lote (`bucket`)** e borracha (clique, arraste contínuo ou `Shift` + arraste retangular) com recálculo de vizinhos em uma única operação no `UndoRedoStack`. Quando um tile fixo (`0 <= tile_id < AUTOTILE_ID_BASE`) estiver selecionado, o canvas MUST pintar/preencher o tile comum diretamente sem cair na faixa legada `TERRAIN_BASE_TILE_IDS`.

#### Scenario: Balde com autotile no editor preenche área em lote com undo único
- **WHEN** o usuário abre o `EditorMainWindow`, seleciona um autotile na paleta unificada, ativa a ferramenta Balde, clica em uma área vazia/cercada no canvas e em seguida pressiona `Ctrl+Z`
- **THEN** toda a região conectada é preenchida com bitmasks coerentes (centro preenchido e bordas recortadas) sincronizando o minimapa, e um único `Ctrl+Z` reverte integralmente a região preenchida e eventuais vizinhos recalculados

#### Scenario: Borracha com clique, arraste contínuo e Shift + retângulo recalcula vizinhos com undo único
- **WHEN** o usuário apaga tiles de autotile no canvas usando a borracha (clique, arraste contínuo ou `Shift` + arraste retangular) e depois aciona `Ctrl+Z`
- **THEN** os vizinhos ortogonais e diagonais afetados atualizam seus bitmasks imediatamente ao apagar, e um único `Ctrl+Z` restaura os tiles apagados e os bitmasks anteriores dos vizinhos

#### Scenario: Ferramentas geométricas aplicam autotile em lote com undo único
- **WHEN** o usuário ativa o modo `Autotile`, seleciona um terreno de autotile e desenha um retângulo, círculo, triângulo ou polígono no canvas
- **THEN** toda a forma é rasterizada e conectada em lote (incluindo vizinhos adjacentes do mesmo terreno), o minimapa é sincronizado e um único `Ctrl+Z` reverte toda a operação

#### Scenario: Paleta e autotile operam em 32×32 por padrão
- **WHEN** o editor carrega um mapa novo padrão sem especificar `tamanho_tile`
- **THEN** a paleta de tileset, a paleta de autotile e o canvas recortam e exibem tiles em `32×32` pixels

#### Scenario: Autotile ligado com tile comum 0..31 não corrompe tileset comum
- **WHEN** o usuário ativa o modo `Autotile`, seleciona um tile comum na faixa `0..31` e pinta no canvas ao lado de outros tiles comuns
- **THEN** apenas a célula pintada recebe o tile comum selecionado e nenhum tile vizinho é alterado por bitmask legado

#### Scenario: Pintura com autotile preserva isolamento entre terrenos
- **WHEN** o usuário pinta uma linha ou retângulo com um terreno de autotile encostando em outro terreno diferente
- **THEN** cada terreno atualiza suas bordas apenas com vizinhos do próprio terreno

#### Scenario: Rolagem vertical na folha de autotile
- **WHEN** a folha de autotile contém múltiplos blocos de terreno empilhados verticalmente além da área visível
- **THEN** a paleta exibe barra de rolagem vertical e permite selecionar qualquer terreno disponível

### Requirement: Renderização RGBA com transparência real no editor
O sistema MUST renderizar tilesets e folhas de autotile em **32×32** preservando o canal alfa (transparência real) no canvas do editor e no minimapa para elementos de sobreposição (árvores, arbustos, montanhas, cercas, telhados, decorações e bordas orgânicas).

#### Scenario: Camada superior com transparência exibe camada inferior em 32×32
- **WHEN** um tile RGBA `32×32` com fundo transparente é pintado em uma camada acima de um tile de piso
- **THEN** os pixels transparentes do tile superior permitem visualizar o piso da camada inferior

### Requirement: Navegação e criação de mapas e submapas na árvore
O sistema MUST permitir criar mapas raiz e submapas (macro e micro regiões) e trocar o mapa ativo no canvas ao selecionar outro nó na árvore de mapas, mantendo `self.maps[self.active_map_id]` permanentemente sincronizado na mesma referência/estado de `canvas.map_data`, `minimap`, `layer_panel` e `event_inspector`. Ao executar `switch_active_map()`, o editor MUST invocar `event_inspector.flush_pending_edits()` antes da troca e isolar/limpar `canvas.history` para o mapa ativo.

#### Scenario: Criar submapa e alternar mapa ativo
- **WHEN** o usuário cria um submapa abaixo do mapa inicial na árvore e seleciona esse submapa
- **THEN** o submapa aparece como filho do mapa inicial na árvore, o canvas/minimap/layer_panel passam a exibir o novo mapa ativo e o inspetor de eventos é ocultado se não houver evento selecionado

#### Scenario: Edições no mapa ativo são preservadas ao abrir configurar mapa
- **WHEN** o usuário pinta tiles ou edita eventos no mapa ativo e abre `configure_map`
- **THEN** `self.maps[self.active_map_id]` reflete exatamente o mesmo estado de `canvas.map_data` e nenhuma edição é perdida ao confirmar ou cancelar o diálogo

#### Scenario: Histórico de desfazer/refazer isolado ao trocar de mapa
- **WHEN** o usuário edita o mapa A, alterna para o mapa B via `switch_active_map()` e aciona desfazer (`Ctrl+Z`)
- **THEN** `canvas.history` foi limpo/isolado na troca de mapa e a ação de desfazer não altera o mapa B nem corrompe o mapa A

#### Scenario: Flush de edições pendentes no EventInspector antes de trocar, redimensionar ou reconfigurar mapa
- **WHEN** o usuário altera um campo de evento no `EventInspector` (sem confirmar manualmente) e aciona troca de mapa, redimensionamento ou `configure_map`
- **THEN** `event_inspector.flush_pending_edits()` é invocado antes da operação e as alterações do evento permanecem salvas no mapa correspondente

### Requirement: Menu de contexto e diálogo de configuração por mapa
O sistema MUST exibir um menu de contexto ao clicar com o botão direito em um mapa na árvore com as opções **Novo mapa**, **Novo submapa**, **Configurar mapa** e **Deletar mapa** (impedindo deletar o único mapa existente). A opção **Configurar mapa** MUST consolidar a configuração de dimensões, nome, tileset e autotile do mapa em torno de `MapConfigDialog`, eliminando diálogos/ações legados redundantes ou mantendo um ponto único coerente que preserve sincronização entre `canvas`, `minimap`, `layer_panel` e `event_inspector`.

#### Scenario: Configurar nome, dimensões e tileset via diálogo
- **WHEN** o usuário abre "Configurar mapa" pelo menu de contexto, altera nome, largura/altura e caminho do tileset PNG e confirma
- **THEN** o mapa ativo é atualizado (redimensionado se necessário), o rótulo na árvore reflete o novo nome e a paleta/canvas/minimap refletem as novas dimensões e o novo tileset

#### Scenario: Reconfiguração unificada mantém todos os painéis sincronizados
- **WHEN** o usuário altera dimensões ou tileset do mapa ativo pelo fluxo unificado de `MapConfigDialog`
- **THEN** `self.maps[self.active_map_id]`, `canvas`, `minimap`, `layer_panel` e `event_inspector` refletem a mesma referência e estado atualizado

#### Scenario: Proteção ao tentar deletar o único mapa
- **WHEN** existe apenas um mapa na árvore e o usuário abre o menu de contexto
- **THEN** a ação "Deletar mapa" está desabilitada e o mapa permanece na árvore

### Requirement: Troca automática de tileset temático por imagem PNG ao trocar mapa
O sistema MUST recarregar automaticamente a paleta de tileset e o canvas com a imagem PNG associada ao mapa selecionado na árvore, mantendo fallback visual seguro caso o arquivo PNG não exista, e MUST preservar integralmente `tileset_path` e `autotile_path` configurados no mapa ativo ao sair do modo `Editar Colisão`, ao executar `_reload_tileset_if_needed()` (durante undo/redo) e ao executar `load_tileset_file()`.

#### Scenario: Trocar para mapa com PNG inexistente não quebra o editor
- **WHEN** o usuário seleciona ou configura um mapa apontando para um arquivo PNG inexistente
- **THEN** o editor não lança exceção não tratada e exibe fallback visual seguro na paleta e no canvas

#### Scenario: Sair do modo Editar Colisão preserva tileset_path temático
- **WHEN** o mapa ativo possui um `tileset_path` temático (diferente do padrão) e o usuário ativa e depois desativa o modo **Editar Colisão**
- **THEN** `map_data["tileset_path"]` e `map_data["autotile_path"]` permanecem inalterados e a paleta restaura a imagem temática correta

#### Scenario: Undo/redo não sobrescreve tileset_path temático
- **WHEN** o mapa ativo possui `tileset_path` temático e o usuário executa desfazer/refazer acionando `_reload_tileset_if_needed()`
- **THEN** `map_data["tileset_path"]` e `map_data["autotile_path"]` permanecem preservados

#### Scenario: Recarregar tileset via load_tileset_file preserva metadados configurados
- **WHEN** `load_tileset_file()` recarrega o tileset do mapa ativo com `tileset_path` temático configurado
- **THEN** `map_data["tileset_path"]` e `map_data["autotile_path"]` não são sobrescritos por valores padrão
