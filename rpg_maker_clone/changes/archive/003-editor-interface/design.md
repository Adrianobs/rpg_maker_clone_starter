# Design 003: Interface do Editor

## Arquitetura
Respeitando `docs/ARCHITECTURE.md`, `editor/` pode importar apenas `core/` e `PySide6`.

### Módulos previstos
1. `editor/main_window.py` (`EditorMainWindow`):
   - `QMainWindow` com barra de ferramentas (seleção de ferramenta de desenho e ações de desfazer/refazer).
   - `QSplitter` horizontal principal contendo:
     - Esquerda: paleta de tileset.
     - Centro: `MapCanvas` com rolagem/centralização e pré-visualização de geometria.
     - Direita: `QSplitter` vertical com `LayerPanel` (5 camadas) e painel inspetor de propriedades.
2. `editor/layer_panel.py` (`LayerPanel`):
   - Lista as 5 camadas na ordem vertical.
   - Controles por camada: checkbox de visibilidade, slider/spinbox de opacidade e botão/checkbox de trava de edição.
   - Emite sinais Qt (`layer_selected`, `visibility_changed`, `opacity_changed`, `lock_changed`).
3. `editor/map_canvas.py` (`MapCanvas`):
   - Recebe eventos de mouse (`mousePressEvent`, `mouseMoveEvent`, `mouseReleaseEvent`, `mouseDoubleClickEvent`).
   - Converte coordenadas de tela para células `(gx, gy)`.
   - Delega o cálculo de células afetadas para `core/drawing_tools.py` (lápis, borracha, balde, retângulo, círculo, triângulo por 3 cliques, polígono livre com pré-visualização antes de fechar).
   - Mantém histórico de desfazer/refazer para cada operação concluída e bloqueia edição quando a camada ativa estiver travada.
4. `tests/ui/test_editor_interface.py`:
   - Usa `pytest-qt` (`qtbot`) para simular redimensionamento de `QSplitter`, alternância de controles do `LayerPanel`, cliques do mouse no `MapCanvas` e desfazer/refazer.
