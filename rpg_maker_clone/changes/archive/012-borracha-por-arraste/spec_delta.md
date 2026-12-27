# Spec Delta: 012-borracha-por-arraste

## Capacidade: `editor_interface`

### MODIFIED Requirements

#### Requirement: Canvas integrado às ferramentas geométricas e desfazer/refazer
O sistema MUST permitir desenhar no canvas usando as ferramentas de `core/drawing_tools.py` (lápis/pincel com pintura por clique ou arraste contínuo agrupado em uma única operação de histórico, borracha com remoção por clique, arraste contínuo agrupado em uma única operação de histórico e apagamento em retângulo com `Shift` + arraste com pré-visualização dinâmica, balde, retângulo e círculo com pré-visualização dinâmica durante o arraste, triângulo por 3 cliques e polígono livre com pré-visualização) e suportar desfazer e refazer.

#### Scenario: Remoção contínua por arraste com borracha agrupada no histórico
- **WHEN** o usuário pressiona o botão esquerdo do mouse com a ferramenta borracha ativa, arrasta sobre múltiplas células de uma camada desbloqueada (inclusive passando por células repetidas) e solta o botão
- **THEN** todas as células percorridas são apagadas uma única vez, um único desfazer reverte todo o traço ao estado anterior e um único refazer restaura a remoção de todo o traço

#### Scenario: Bloqueio de borracha por arraste em camada travada
- **WHEN** o usuário ativa a trava de edição em uma camada, pressiona o botão esquerdo e arrasta com a borracha sobre o canvas (com ou sem `Shift`)
- **THEN** nenhuma célula da camada travada é alterada e nenhuma operação é registrada no histórico

#### Scenario: Pré-visualização dinâmica e apagamento em retângulo com Shift + borracha
- **WHEN** o usuário seleciona a ferramenta borracha, segura `Shift`, pressiona o botão esquerdo em uma célula inicial e move o mouse para outra célula sem soltar
- **THEN** o canvas exibe um preview/contorno retangular dinâmico sem alterar ainda a camada ativa, e ao soltar o botão esquerdo apaga todos os tiles da camada ativa dentro desse retângulo em uma única operação no histórico de desfazer/refazer

### ADDED Requirements

#### Requirement: Limpeza de estado de arraste e preview da borracha
O sistema MUST limpar imediatamente o estado de arraste contínuo e o preview retangular da borracha ao trocar de ferramenta, trocar de camada ou entrar em modo de eventos ou colisão.

#### Scenario: Troca de ferramenta ou camada durante preview da borracha
- **WHEN** o usuário possui um estado de arraste ou preview retangular ativo na borracha e troca de ferramenta, troca de camada ou entra em modo de eventos/colisão
- **THEN** o preview é removido, o arraste é cancelado e nenhuma célula é apagada indevidamente

---

## Capacidade: `ferramentas_desenho`

### MODIFIED Requirements

#### Requirement: Ferramentas geométricas e preenchimento
O sistema MUST implementar lápis/pincel (suportando aplicação pontual e agrupamento de traço contínuo em lote), borracha (suportando remoção pontual, agrupamento de traço contínuo em lote e remoção retangular em lote), balde, retângulo, círculo, triângulo por 3 vértices e polígono livre por lista de vértices apenas na camada ativa. O sistema MUST suportar desfazer e refazer operações em lote.

#### Scenario: Traço contínuo de borracha em lote e desfazer
- **WHEN** o usuário aplica uma sequência contínua de células no mesmo traço de borracha e em seguida aciona desfazer
- **THEN** todas as células alteradas no traço retornam exatamente aos valores anteriores à operação

#### Scenario: Remoção retangular em lote com borracha e desfazer
- **WHEN** o usuário apaga uma região retangular com a borracha e em seguida aciona desfazer
- **THEN** todas as células alteradas dentro do retângulo retornam exatamente aos valores anteriores à operação
