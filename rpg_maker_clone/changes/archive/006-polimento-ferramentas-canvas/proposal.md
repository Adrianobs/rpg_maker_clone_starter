# Proposal: 006-polimento-ferramentas-canvas

## Objetivo
Melhorar a ergonomia das ferramentas de desenho no canvas do editor (`editor_interface` / `ferramentas_desenho`) em dois pontos: permitir pintura contínua por arraste com a ferramenta pincel/lápis (agrupando o traço inteiro em uma única entrada no histórico de undo/redo) e exibir pré-visualização dinâmica durante o arraste ao usar as ferramentas de retângulo e círculo antes de soltar o botão do mouse, seguindo o padrão visual já adotado em triângulo e polígono.

## Escopo
### Dentro do escopo
- Pintura contínua por arraste com o botão esquerdo do mouse na ferramenta pincel (e comportamento consistente ao pressionar, mover por múltiplas células e soltar), consolidando todo o traço em uma única operação reversível no histórico de desfazer/refazer.
- Pré-visualização (contorno/preview) dinâmica no canvas durante o arraste com as ferramentas de retângulo e círculo, atualizada conforme o cursor se move e confirmada apenas ao soltar o botão esquerdo.
- Cancelamento limpo do preview/traço caso o usuário solte fora da área válida ou troque de ferramenta durante a interação.
- Testes automatizados de interface (`pytest-qt`) em `tests/ui/` simulando pressionar, arrastar e soltar o mouse para pincel contínuo (com undo/redo) e para preview de retângulo e círculo.

### Fora do escopo
- Alterações em schemas JSON (`schemas/`).
- Redimensionamento de mapa (`007-redimensionar-mapa`).
- Tilesets em imagem PNG (`008-tileset-imagem-png`).
- Edição de eventos, camada de colisão, zoom/pan, conta-gotas ou atalhos de teclado (`009` a `011`).

## Critérios de Aceite (WHEN/THEN)
- **WHEN** o usuário pressiona o botão esquerdo do mouse com a ferramenta pincel/lápis ativa, arrasta por várias células da camada ativa desbloqueada e solta o botão **THEN** todas as células percorridas recebem o tile selecionado.
- **WHEN** o usuário aciona desfazer após um traço contínuo de pincel por múltiplas células **THEN** todas as células pintadas naquele arraste são revertidas de uma só vez ao estado anterior, e restauradas juntas ao acionar refazer.
- **WHEN** o usuário pressiona o botão esquerdo em uma camada travada e arrasta com o pincel **THEN** nenhuma célula é alterada e nenhuma operação é empilhada no histórico de desfazer/refazer.
- **WHEN** o usuário seleciona retângulo ou círculo, pressiona o botão esquerdo em uma célula inicial e arrasta o cursor para outra célula sem soltar **THEN** o canvas exibe uma pré-visualização dinâmica da forma antes da confirmação, sem alterar ainda a matriz da camada nem o histórico.
- **WHEN** o usuário solta o botão esquerdo após arrastar com retângulo ou círculo **THEN** a forma final é aplicada à camada ativa como uma única operação no histórico de desfazer/refazer e a pré-visualização é limpa.
