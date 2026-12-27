# Especificação Viva: Ferramentas de Desenho

## Requirements

### Requirement: Ferramentas geométricas e preenchimento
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
