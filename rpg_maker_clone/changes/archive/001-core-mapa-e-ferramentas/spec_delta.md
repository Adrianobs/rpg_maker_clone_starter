# Spec Delta 001

## ADDED Requirements

### Requirement: Persistência de mapa com 5 camadas
O sistema MUST criar, salvar e carregar mapas em UTF-8 contendo exatamente 5 camadas. O sistema MUST rejeitar arquivos fora do schema com erro explícito.

#### Scenario: Gravar e recarregar mapa válido
- **WHEN** um mapa de 20 por 15 tiles recebe valores nas camadas 0 e 4 e é salvo em disco
- **THEN** o arquivo recarregado contém exatamente as mesmas dimensões, metadados e matrizes de tiles

#### Scenario: Arquivo com camada faltando
- **WHEN** um JSON contendo apenas 3 camadas é carregado
- **THEN** o sistema levanta exceção de validação sem retornar mapa parcial

### Requirement: Repositório de variáveis tipadas
O sistema MUST permitir criar, ler, atualizar e remover variáveis dos tipos int, float, str, bool e list, sem limite numérico de quantidade. O sistema MUST validar o tipo na atribuição e salvar/carregar em UTF-8 conforme `schemas/variables.schema.json`.

#### Scenario: Salvar e carregar tipos mistos
- **WHEN** o usuário cadastra uma variável int, uma float, uma str com acentos, uma bool e uma list e salva em disco
- **THEN** ao recarregar o arquivo todos os tipos e valores permanecem idênticos

#### Scenario: Tipo incompatível
- **WHEN** uma variável declarada como int recebe uma string
- **THEN** o sistema levanta ValueError ou TypeError explícito

### Requirement: Ferramentas geométricas e preenchimento
O sistema MUST implementar lápis, borracha, balde, retângulo, círculo, triângulo por 3 vértices e polígono livre por lista de vértices apenas na camada ativa. O sistema MUST suportar desfazer e refazer operações em lote.

#### Scenario: Balde em área cercada
- **WHEN** o usuário aplica o balde dentro de uma região fechada por tiles de valor 5
- **THEN** apenas as células internas à região mudam para o novo tile, preservando a borda e as demais camadas

#### Scenario: Polígono e desfazer
- **WHEN** o usuário envia 4 vértices fechando um polígono e em seguida chama desfazer
- **THEN** a camada retorna exatamente à matriz anterior à operação
