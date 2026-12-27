# Spec Delta: 006-polimento-ferramentas-canvas

Capacidades afetadas: `editor_interface`, `ferramentas_desenho`.

## MODIFIED Requirements

### Requirement: Canvas integrado às ferramentas geométricas e desfazer/refazer
*(Origem: `specs/capacidades/editor_interface/spec.md`)*

O sistema MUST permitir desenhar no canvas usando as ferramentas de `core/drawing_tools.py` (lápis/pincel com pintura por clique ou arraste contínuo agrupado em uma única operação de histórico, borracha, balde, retângulo e círculo com pré-visualização dinâmica durante o arraste, triângulo por 3 cliques e polígono livre com pré-visualização) e suportar desfazer e refazer.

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

---

### Requirement: Ferramentas geométricas e preenchimento
*(Origem: `specs/capacidades/ferramentas_desenho/spec.md`)*

O sistema MUST implementar lápis/pincel (suportando aplicação pontual e agrupamento de traço contínuo em lote), borracha, balde, retângulo, círculo, triângulo por 3 vértices e polígono livre por lista de vértices apenas na camada ativa. O sistema MUST suportar desfazer e refazer operações em lote.

#### Scenario: Balde em área cercada
- **WHEN** o usuário aplica o balde dentro de uma região fechada por tiles de valor 5
- **THEN** apenas as células internas à região mudam para o novo tile, preservando a borda e as demais camadas

#### Scenario: Polígono e desfazer
- **WHEN** o usuário envia 4 vértices fechando um polígono e em seguida chama desfazer
- **THEN** a camada retorna exatamente à matriz anterior à operação

#### Scenario: Traço contínuo de pincel em lote e desfazer
- **WHEN** o usuário aplica uma sequência contínua de células no mesmo traço de pincel e em seguida aciona desfazer
- **THEN** todas as células alteradas no traço retornam exatamente aos valores anteriores à operação
