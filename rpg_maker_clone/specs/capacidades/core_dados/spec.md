# Especificação Viva: Core de Dados

## Requirements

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

### Requirement: Redimensionamento de mapa com 5 camadas
O sistema MUST fornecer uma função em `core/map_data.py` para redimensionar um mapa existente para novas `largura` e `altura` (inteiros >= 1). O sistema MUST preservar os tiles existentes na região comum `(0..min(largura_antiga, nova_largura)-1, 0..min(altura_antiga, nova_altura)-1)` em todas as 5 camadas, preencher novas células com `-1` ao expandir, recortar excedentes ao reduzir e manter o mapa válido perante `schemas/map.schema.json`.

#### Scenario: Expandir mapa preservando tiles existentes
- **WHEN** um mapa de dimensões menores é redimensionado para uma largura e altura maiores
- **THEN** os tiles originais permanecem nas mesmas coordenadas em todas as 5 camadas, as células novas recebem `-1`, `largura` e `altura` são atualizadas e o mapa passa na validação de `schemas/map.schema.json`

#### Scenario: Reduzir mapa recortando camadas
- **WHEN** um mapa é redimensionado para uma largura e altura menores
- **THEN** todas as 5 camadas têm exatamente `nova_altura` linhas e `nova_largura` colunas, os tiles dentro da área preservada permanecem intactos e o mapa passa na validação de `schemas/map.schema.json`

#### Scenario: Dimensões inválidas no redimensionamento
- **WHEN** a função de redimensionamento recebe `largura < 1`, `altura < 1` ou tipo não inteiro
- **THEN** o sistema levanta `ValueError` sem retornar um mapa inválido
