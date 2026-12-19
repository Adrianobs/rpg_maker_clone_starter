# Proposal 003: Interface do Editor

## Objetivo
Construir a interface desktop do editor em `PySide6` otimizada para monitores wide e ultrawide, com painéis redimensionáveis via `QSplitter`, seletor completo das 5 camadas, canvas de edição integrado às ferramentas geométricas de `core/drawing_tools.py` e histórico de desfazer/refazer.

## Escopo
- Janela principal (`editor/main_window.py`) com layout em `QSplitter` para paleta de tileset, canvas do mapa central, lista de 5 camadas e inspetor de propriedades.
- Seletor de camadas (`editor/layer_panel.py`) com visibilidade, opacidade (`0.0`–`1.0`) e trava de edição.
- Canvas de edição (`editor/map_canvas.py`) integrando lápis, borracha, balde, retângulo, círculo, triângulo por 3 cliques, polígono livre com pré-visualização antes de fechar, e suporte a desfazer/refazer.
- Testes automatizados de interface com `pytest-qt` em `tests/ui/test_editor_interface.py`.

## Fora de escopo
- Execução direta do loop `pygame-ce` embutido na janela do Qt (o acionamento do `runtime/` permanece isolado via subprocesso ou modo de teste).
- Edição visual de formulários de eventos no-code (mudança futura).
