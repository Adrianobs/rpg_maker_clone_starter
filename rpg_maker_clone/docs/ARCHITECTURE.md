# Mapa de Arquitetura

## Camadas e responsabilidades
- `core/`: lógica pura de dados, validação JSON Schema, variáveis tipadas, algoritmos geométricos, histórico de desfazer e refazer, e modelo de eventos. Sem interface gráfica.
- `runtime/`: motor de execução em pygame-ce com loop de passo fixo, movimento diagonal em ponto flutuante, colisão contínua, ordenação de 5 camadas e interpretador sequencial de eventos.
- `editor/`: interface desktop em PySide6 com painéis redimensionáveis para monitores wide e ultrawide, canvas de edição, seletor de camadas, paleta de tileset e formulários no-code.
- `schemas/`: contratos JSON Schema usados na validação automática de arquivos do projeto.
- `tests/`: três suítes independentes, sendo `unit/` para algoritmos e dados, `integration/` para simulação headless de teclado e colisão no motor, e `ui/` para simulação de mouse e divisores via pytest-qt.

## Fronteiras de importação
- `core/` pode importar apenas biblioteca padrão do Python e `jsonschema`.
- `runtime/` pode importar `core/` e `pygame`. Não pode importar `editor/` nem `PySide6`.
- `editor/` pode importar `core/`, `PySide6` e acionar `runtime/` apenas via subprocesso ou modo de teste isolado.
