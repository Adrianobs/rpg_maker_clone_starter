# Especificação Viva: Interface do Editor

## Requirements

### Requirement: Janela principal redimensionável para monitores wide e ultrawide
O sistema MUST exibir uma janela principal em `PySide6` usando `QSplitter` horizontal com **barra lateral esquerda única** (consolidando Paleta de Tileset, espaço/placeholder para Árvore de Mapas, `LayerPanel`, `MinimapWidget` e `EventInspector`) e canvas central à direita, **sem barra lateral direita**. A barra lateral esquerda MUST usar `QSplitter` vertical e seções colapsáveis que permitam redimensionar alturas e minimizar/expandir cada painel individualmente.

#### Scenario: Redimensionamento de divisores e ausência de barra lateral direita
- **WHEN** o usuário abre o `EditorMainWindow` e redimensiona o `QSplitter` horizontal entre a barra lateral esquerda e o canvas central
- **THEN** não existe barra lateral direita e as larguras da barra esquerda e do canvas são atualizadas sem colapsar ou quebrar o layout da janela

#### Scenario: Minimizar e expandir seções da barra lateral esquerda
- **WHEN** o usuário clica no cabeçalho colapsável de uma seção da barra lateral esquerda (Paleta de Tileset, Árvore de Mapas, Camadas, Minimapa ou Inspetor)
- **THEN** o conteúdo dessa seção é ocultado ao minimizar e exibido novamente ao expandir, sem afetar o estado das demais seções

### Requirement: Barra de ferramentas superior com ícones e tooltips
O sistema MUST exibir na barra de ferramentas superior (`QToolBar`) ícones limpos (`QIcon` gerados programaticamente via `QPainter` ou `QStyle`, sem depender de arquivos externos faltantes) e tooltips descritivos para as ferramentas de edição (pincel, borracha, balde, retângulo, círculo, triângulo, polígono, seleção) e ações de histórico (desfazer/refazer), substituindo botões de texto longo.

#### Scenario: Ferramentas com ícones e tooltips válidos na toolbar
- **WHEN** o usuário abre o `EditorMainWindow` e inspeciona a barra de ferramentas superior
- **THEN** cada ferramenta de edição e ação de desfazer/refazer possui `QIcon` não nulo e tooltip descritivo não vazio

### Requirement: Seletor das 5 camadas com controles de edição
O sistema MUST permitir selecionar qualquer uma das 5 camadas e controlar sua visibilidade, opacidade e trava de edição, persistindo imediatamente `visivel`, `opacidade` e `travada` em `map_data["camadas"]`.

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
O sistema MUST permitir alternar para um modo de edição de eventos sobreposto às camadas do mapa no editor, selecionando eventos existentes para edição ou criando novos eventos em células vazias sem alterar os tiles das camadas.

#### Scenario: Criação e seleção de evento na célula
- **WHEN** o usuário ativa o modo de eventos e clica em uma célula vazia do canvas
- **THEN** um evento é criado e selecionado naquela coordenada sem alterar os tiles das camadas

#### Scenario: Seleção e reabertura de evento existente
- **WHEN** o usuário ativa o modo de eventos e clica em uma célula que já possui um evento
- **THEN** o evento existente é selecionado (sem criar duplicata) e seus dados atuais (sprite, posição, direção, rota de movimento, páginas condicionais e comandos) são carregados no inspetor

### Requirement: Inspetor visual de evento e editor no-code de páginas
O sistema MUST oferecer um inspetor visual com sprite, posição inicial (restrita aos limites do mapa e protegida contra sobrescrita de célula já ocupada por outro evento), direção, rota de movimento manual, páginas condicionais e construtor visual de comandos no-code em JSON, **permanecendo oculto contextualmente enquanto nenhum evento estiver selecionado** e sincronizando edições pendentes antes de salvar ou iniciar o teste rápido.

#### Scenario: Ocultamento automático ao desselecionar ou trocar de camada
- **WHEN** o usuário possui um evento selecionado (com o `EventInspector` visível) e clica em um tile vazio ou troca de camada/sai do modo de eventos
- **THEN** o `EventInspector` é ocultado automaticamente

#### Scenario: Exibição contextual ao selecionar evento
- **WHEN** o usuário seleciona um evento existente ou cria um evento no modo de eventos
- **THEN** o `EventInspector` torna-se visível com os dados do evento selecionado carregados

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
O sistema MUST exibir na paleta do editor os recortes reais de um tileset PNG com largura fixa em múltiplos de `tamanho_tile` e altura dinâmica múltipla de `tamanho_tile`, usando barra de rolagem vertical (`QScrollArea`) quando a altura exceder a área visível.

#### Scenario: Carregamento e exibição de tileset PNG válido
- **WHEN** o editor carrega um mapa cujo `tileset_id` aponta para um PNG válido com dimensões múltiplas de `tamanho_tile`
- **THEN** a paleta exibe os recortes fatiados por índice (`col = tile_id % cols`, `row = tile_id // cols`) com rolagem vertical e permite selecionar qualquer tile válido

#### Scenario: Fallback seguro quando o PNG não existe
- **WHEN** o arquivo PNG referente ao `tileset_id` não existe ou falha ao carregar
- **THEN** o editor não lança exceção não tratada e exibe um fallback visual seguro na paleta e no canvas

### Requirement: Renderização de tiles reais no canvas do editor
O sistema MUST desenhar os tiles das 5 camadas no canvas do editor usando os recortes reais do PNG carregado, respeitando a visibilidade e a opacidade de cada camada.

#### Scenario: Pintura com tile real do PNG no canvas
- **WHEN** o usuário seleciona um tile na paleta PNG e pinta em uma camada visível e desbloqueada
- **THEN** o canvas exibe o recorte real correspondente àquele `tile_id` na célula pintada

### Requirement: Modo de edição visual de colisão no editor
O sistema MUST oferecer uma ação/modo **Editar Colisão** (mutuamente exclusiva na barra de ferramentas com **Modo Eventos**) no `editor/` que exibe um overlay semitransparente sobre células bloqueadas, permite pintar/apagar a matriz `colisao` com `lápis`, `borracha`, `Shift + borracha` (retangular) e `retângulo` sem alterar as 5 camadas visuais de tiles, e suporta desfazer/refazer no histórico.

#### Scenario: Pintar e apagar colisão sem alterar tiles
- **WHEN** o usuário ativa **Editar Colisão** e usa `lápis`, `borracha` ou `retângulo` sobre células do canvas
- **THEN** apenas `map_data["colisao"]` é atualizado com `1` ou `0`, enquanto `map_data["camadas"]` permanece inalterado

### Requirement: Conta-gotas (Eyedropper) no canvas
O sistema MUST permitir copiar o tile sob o cursor no canvas usando clique com o botão direito ou `Alt + clique` esquerdo, selecionando automaticamente esse `tile_id` no pincel/paleta, com fallback para a primeira camada visível não vazia.

### Requirement: Zoom e Pan no canvas
O sistema MUST suportar zoom via `Ctrl + roda do mouse` com limites seguros de escala e navegação (pan) arrastando com o botão do meio do mouse ou `Espaço + arraste`.

### Requirement: Grade alternável, seleção retangular e atalhos de teclado
O sistema MUST oferecer a ferramenta **Seleção** para cópia e colagem retangular multicamada e os atalhos de teclado no editor (`G` para grade, `B` para pincel, `E` para borracha, `F` para balde, `Ctrl+C` para copiar região, `Ctrl+V` para colar região, `Ctrl+Z` para desfazer e `Ctrl+Y` para refazer), sem interceptar teclas simples durante digitação em campos de texto.

### Requirement: Minimapa / Visão geral do mapa
O sistema MUST exibir um minimapa com a visão geral das camadas visíveis do mapa inteiro e um retângulo indicando a área realmente visível da viewport do `QScrollArea` combinada ao zoom e pan do canvas.

### Requirement: Modo opcional de autotile ao pintar
O sistema MUST oferecer um modo opcional no editor que, quando ativado, usa o cálculo de autotile de `core/` para ajustar automaticamente bordas e cantos ao pintar grama, água ou estrada tanto por clique quanto durante o arraste contínuo do pincel.
