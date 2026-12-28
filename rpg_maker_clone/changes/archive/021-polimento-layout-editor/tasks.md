# Tasks: 021-polimento-layout-editor

## Tarefas de Implementação
- [x] **1. Contraste dos ícones inativos na toolbar (`editor/icons.py`, `editor/main_window.py`)**
  - Atualizar a cor padrão dos ícones gerados programaticamente em `editor/icons.py` para alto contraste sobre fundo escuro (ex.: `#D0D7DE`).
  - Ajustar o estilo da barra de ferramentas superior em `editor/main_window.py` garantindo contraste nítido entre estado inativo, hover e estado ativo/selecionado.
  - Adicionar/ajustar ícones dedicados em `editor/icons.py` para os 7 itens da barra de camadas (5 camadas de tiles, Eventos e Colisão).

- [x] **2. Paleta de tiles responsiva com wrap vertical (`editor/tileset_palette.py`, `editor/collision_palette.py`)**
  - Configurar `ScrollBarAlwaysOff` na horizontal e `ScrollBarAsNeeded` na vertical nas áreas de rolagem de `TilesetPalette` e `AutotilePalette` (e alinhar `CollisionPalette` se aplicável).
  - Implementar cálculo dinâmico de colunas (`display_cols = max(1, available_width // tile_display_size)`) reagindo a `resizeEvent` (ao mover o `QSplitter` ou redimensionar a janela), quebrando os tiles para baixo sem expandir horizontalmente.
  - Garantir que `paintEvent` e `mousePressEvent` usem `display_cols` mantendo o mapeamento fiel do `tile_id` lógico em relação ao recorte original do PNG.

- [x] **3. Barra horizontal compacta de 7 ícones acima da paleta de tiles (`editor/layer_panel.py`, `editor/main_window.py`)**
  - Refatorar `LayerPanel` para exibir uma barra horizontal compacta com 7 ícones mutuamente exclusivos (5 camadas + Eventos + Colisão), todos com tooltips descritivos e destaque visual do item ativo.
  - Posicionar o seletor de camadas diretamente acima da paleta de tiles na barra lateral esquerda em `editor/main_window.py`.
  - Conectar os 7 ícones à seleção de camada, Modo Eventos e Modo Editar Colisão, mantendo controles compactos de visibilidade, opacidade e trava das 5 camadas sincronizados com `map_data["camadas"]`, `canvas`, `minimap`, `layer_panel` e `event_inspector`.

- [x] **4. Ocultamento total do Inspetor de Eventos quando nenhum evento está selecionado (`editor/main_window.py`, `editor/collapsible_section.py`, `editor/event_inspector.py`)**
  - Garantir que tanto o container/seção quanto o `EventInspector` fiquem com `setVisible(False)` (zero espaço vertical na barra lateral esquerda) ao abrir o editor e sempre que nenhum evento estiver selecionado (clique em célula vazia, deleção, troca de camada/modo, troca de mapa).
  - Garantir que a seção e o `EventInspector` voltem a ficar visíveis (`setVisible(True)`) ao selecionar ou criar um evento na camada de Eventos.

- [x] **5. Testes de UI reais com `pytest-qt` (`tests/ui/`)**
  - Criar `tests/ui/test_layout_polish_ui.py` instanciando `EditorMainWindow()` e validando via interações reais:
    - contraste dos ícones inativos na toolbar;
    - paleta responsiva (`TilesetPalette` e `AutotilePalette`) com `ScrollBarAlwaysOff` na horizontal e recálculo dinâmico de colunas ao redimensionar o `QSplitter`/janela;
    - barra de 7 ícones posicionada acima da paleta de tiles, com tooltips, destaque do ativo e troca funcional entre camadas, Eventos e Colisão;
    - inspetor de eventos (e sua seção) totalmente oculto sem evento selecionado e visível ao selecionar/criar um evento na camada de Eventos.
  - Atualizar testes existentes em `tests/ui/` apenas onde o comportamento mudou explicitamente conforme `spec_delta.md`, sem enfraquecer asserts de regressão.

## Finalização e Validação
- [x] **6. Atualizar especificação viva**
  - Aplicar as alterações de `changes/021-polimento-layout-editor/spec_delta.md` em `specs/capacidades/editor_interface/spec.md`.
- [x] **7. Validação completa obrigatória**
  - Executar `<PYTHON_VENV> scripts/verify_all.py` (arquitetura, `ruff check .` e `pytest` completo) e garantir 100% de aprovação sem erros.
- [x] **8. Arquivamento da mudança**
  - Atualizar o status do item 021 em `docs/BACKLOG.md` e mover `changes/021-polimento-layout-editor/` para `changes/archive/`.
