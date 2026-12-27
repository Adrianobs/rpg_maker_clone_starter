# Proposal: 007-redimensionar-mapa

## Objetivo
Permitir redimensionar um mapa existente (alterando `largura` e `altura`) tanto na camada de dados (`core/map_data.py`) quanto na interface do editor (`editor/`), preservando os tiles existentes na região mantida, preenchendo células novas com `-1` ao expandir e recortando ao reduzir.

## Escopo
- Entra nesta mudança:
  - Função em `core/map_data.py` para redimensionar todas as 5 camadas de um mapa existente, atualizando `largura` e `altura` e mantendo compatibilidade com `schemas/map.schema.json`.
  - Validação de dimensões inválidas (ex.: `largura < 1`, `altura < 1` ou tipos não inteiros).
  - Opção/diálogo na janela principal do editor (menu ou botão "Redimensionar Mapa") para informar nova largura e altura, atualizar o canvas do editor e o histórico/estado do mapa, se aplicável.
  - Testes unitários em `tests/unit/` e testes de interface em `tests/ui/` com `pytest-qt`.
- Fica explicitamente fora:
  - Alteração de `schemas/map.schema.json` (o schema atual já suporta qualquer `largura >= 1` e `altura >= 1`).
  - Redimensionamento ancorado em cantos/direções específicas (ex.: expandir pela esquerda/topo); o redimensionamento preserva a origem `(0, 0)`.
  - Alterações em `runtime/`.

## Critérios de Aceite (WHEN/THEN)
- **WHEN** um mapa existente é redimensionado para uma largura ou altura maior **THEN** os tiles da região original `(0..largura_antiga-1, 0..altura_antiga-1)` são preservados nas 5 camadas, as novas células são preenchidas com `-1` e `largura`/`altura` refletem os novos valores.
- **WHEN** um mapa existente é redimensionado para uma largura ou altura menor **THEN** as 5 camadas são recortadas para `(0..nova_largura-1, 0..nova_altura-1)`, os tiles dentro da região preservada permanecem intactos e o mapa continua válido perante `schemas/map.schema.json`.
- **WHEN** o usuário informa dimensões inválidas (menores que 1 ou não inteiras) na função do `core/map_data.py` **THEN** o sistema levanta `ValueError` sem corromper o mapa original.
- **WHEN** o usuário aciona a opção "Redimensionar Mapa" no editor, informa novas dimensões válidas e confirma **THEN** o mapa ativo e o canvas do editor são atualizados para o novo tamanho preservando os tiles existentes.
- **WHEN** o usuário cancela o diálogo "Redimensionar Mapa" no editor **THEN** o mapa ativo e o canvas permanecem inalterados.
