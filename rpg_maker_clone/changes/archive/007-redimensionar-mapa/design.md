# Design: 007-redimensionar-mapa

## Arquivos a Criar / Alterar
- `core/map_data.py` (alterar): adicionar função para redimensionar um mapa existente (`largura`, `altura`), preservando os tiles na região comum das 5 camadas, preenchendo novas células com `-1` ao expandir, recortando ao reduzir e validando `nova_largura >= 1` e `nova_altura >= 1` contra `schemas/map.schema.json`.
- `editor/main_window.py` (alterar): adicionar ação/botão/menu "Redimensionar Mapa" com diálogo para entrada de nova largura e altura (valores inteiros mínimos `>= 1`), aplicando o redimensionamento via `core/map_data.py`, atualizando o canvas do editor e o histórico/estado do mapa, se aplicável.
- `tests/unit/test_map_resize.py` (criar): testes unitários cobrindo expansão, redução, redimensionamento misto (expandir um eixo e reduzir outro), dimensões inválidas e validação com `schemas/map.schema.json`.
- `tests/ui/test_resize_map_ui.py` (criar): testes de interface com `pytest-qt` cobrindo o diálogo "Redimensionar Mapa" (confirmação com novas dimensões atualizando o canvas/mapa e cancelamento mantendo o estado anterior).

## Contratos e Schemas
- `schemas/map.schema.json`: não requer alterações; já define `largura` e `altura` como inteiros com `minimum: 1`, `camadas` com `minItems: 5` / `maxItems: 5` e células em `dados` como inteiros com `minimum: -1`.
- Fronteiras de camada impactadas:
  - `core/`: permanece livre de dependências gráficas (apenas stdlib e `jsonschema`).
  - `editor/`: importa apenas `core/` e `PySide6`.
  - `runtime/`: sem alterações.

## Riscos e Regressão
- **Preservação de dados ao reduzir:** ao reduzir o mapa, tiles fora da nova área são descartados intencionalmente; no editor, o diálogo deve iniciar com a largura e altura atuais do mapa para evitar reduções acidentais.
- **Consistência das 5 camadas:** garantir que todas as 5 matrizes `dados` tenham exatamente `nova_altura` linhas e cada linha tenha exatamente `nova_largura` colunas.
- **Estado do canvas e layout:** ao atualizar o tamanho do canvas no editor, garantir que a área de desenho/rolagem seja atualizada sem quebrar os divisores `QSplitter` ou ferramentas existentes.
- **Persistência UTF-8:** mapas redimensionados devem continuar podendo ser salvos e recarregados em UTF-8 sem erro de validação.
