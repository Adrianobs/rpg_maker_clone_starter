# Spec Delta: 007-redimensionar-mapa

## Capacidade: `core_dados`

### ADDED Requirements

#### Requirement: Redimensionamento de mapa com 5 camadas
O sistema MUST fornecer uma função em `core/map_data.py` para redimensionar um mapa existente para novas `largura` e `altura` (inteiros >= 1). O sistema MUST preservar os tiles existentes na região comum `(0..min(largura_antiga, nova_largura)-1, 0..min(altura_antiga, nova_altura)-1)` em todas as 5 camadas, preencher novas células com `-1` ao expandir, recortar excedentes ao reduzir e manter o mapa válido perante `schemas/map.schema.json`.

##### Scenario: Expandir mapa preservando tiles existentes
- **WHEN** um mapa de dimensões menores é redimensionado para uma largura e altura maiores
- **THEN** os tiles originais permanecem nas mesmas coordenadas em todas as 5 camadas, as células novas recebem `-1`, `largura` e `altura` são atualizadas e o mapa passa na validação de `schemas/map.schema.json`

##### Scenario: Reduzir mapa recortando camadas
- **WHEN** um mapa é redimensionado para uma largura e altura menores
- **THEN** todas as 5 camadas têm exatamente `nova_altura` linhas e `nova_largura` colunas, os tiles dentro da área preservada permanecem intactos e o mapa passa na validação de `schemas/map.schema.json`

##### Scenario: Dimensões inválidas no redimensionamento
- **WHEN** a função de redimensionamento recebe `largura < 1`, `altura < 1` ou tipo não inteiro
- **THEN** o sistema levanta `ValueError` sem retornar um mapa inválido

---

## Capacidade: `editor_interface`

### ADDED Requirements

#### Requirement: Ação e diálogo para redimensionar o mapa ativo
O sistema MUST oferecer uma opção/diálogo "Redimensionar Mapa" na janela principal do editor permitindo ao usuário informar nova largura e altura (inteiros >= 1). Ao confirmar, o editor MUST aplicar o redimensionamento via `core/map_data.py` e atualizar o canvas (e o estado/histórico do mapa, se aplicável).

##### Scenario: Confirmar redimensionamento no editor
- **WHEN** o usuário aciona "Redimensionar Mapa", informa nova largura e altura válidas e confirma o diálogo
- **THEN** o mapa ativo assume as novas dimensões e o canvas do editor é atualizado preservando os tiles existentes

##### Scenario: Cancelar redimensionamento no editor
- **WHEN** o usuário abre o diálogo "Redimensionar Mapa" e cancela a ação
- **THEN** as dimensões do mapa ativo e o canvas permanecem inalterados
