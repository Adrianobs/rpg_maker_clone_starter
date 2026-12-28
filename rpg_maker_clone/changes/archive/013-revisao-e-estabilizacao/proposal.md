# Proposal: 013-revisao-e-estabilizacao

## Objetivo
Estabilizar o editor (`PySide6`), o núcleo puro (`core/`) e o motor de execução (`pygame-ce` em `runtime/`) após auditoria completa das mudanças `001` a `012`. Embora `scripts/verify_all.py` retornasse `OK`, a auditoria empírica identificou falhas críticas mascaradas por mocks excessivos e chamadas diretas a métodos internos nos testes de interface e integração.

## Resumo Executivo dos Bugs Reais Encontrados
1. **Crash ao redimensionar o mapa padrão do editor (`ValidationError`) e dessincronização pós-resize (`007`):**
   - `create_empty_map()` em `editor/map_canvas.py` omitia campos obrigatórios de `schemas/map.schema.json` (`id`, `nome`, `tamanho_tile`, `tileset_id` e metadados das 5 camadas), fazendo **Redimensionar Mapa** falhar com `jsonschema.ValidationError` ao abrir `EditorMainWindow()` sem mapa externo.
   - `resize_active_map()` substituía a referência `self.canvas.map_data` sem atualizar `events`/`selected_event_cell`, sem podar eventos fora dos novos limites em `resize_map`, sem recalcular `viewport_rect` do minimapa, sem atualizar `sizeHint`/`updateGeometry()` no `QScrollArea` e apagando todo o `UndoRedoStack` em vez de permitir `Ctrl+Z`/`Ctrl+Y` do redimensionamento.
2. **Dessincronização entre `LayerPanel`, `MapCanvas`, `MinimapWidget` e `map_data` (`003`, `010`, `011`):**
   - `LayerPanel` usava nomes e grupos fixos divergentes de `core/map_data.py` e nunca gravava `visivel`, `opacidade` e `travada` de volta em `map_data["camadas"]`.
   - `MinimapWidget` ignorava visibilidade de camadas e `MapCanvas.get_viewport_rect()` dividia `self.width()` (esticado pelo `QScrollArea`) pela largura do mapa, mantendo o retângulo amarelo travado em `1.0 x 1.0` mesmo com zoom de `400%` e ignorando a rolagem das barras do `QScrollArea`.
3. **Falha no carregamento padrão do Tileset PNG (`008`) e ausência de sincronização:**
   - `core.map_data.create_map()` definia `tileset_id="default"` em vez de `DEFAULT_TILESET_ID` (`"tileset_padrao"`), fazendo todo mapa criado por `create_map()` cair em modo fallback colorido em vez de carregar `assets/tilesets/tileset_padrao.png`.
   - `MapCanvas` ignorava `map_data["tamanho_tile"]` na inicialização, e `TilesetPalette.load_tileset()` podia resetar `selected_tile_id` sem notificar o canvas.
4. **Falha fatal no Teste Rápido (`python -m runtime` inexistente) (`005`, `008`, `010`):**
   - `EditorMainWindow.launch_quick_test()` executava `python -m runtime --map ... --variables ...`, mas `runtime/__main__.py` nunca foi implementado, causando erro imediato de execução (`No module named runtime.__main__`). Também não havia `editor/__main__.py`.
5. **Bugs em Modo de Eventos e Inspetor (`004`, `009`):**
   - `EventInspector` iniciava habilitado com um `event_1` fictício em `(0, 0)`: editar qualquer campo ou clicar em **Salvar evento** sem selecionar célula injetava evento fantasma em `map_data["eventos"]`.
   - `pos_x_spin`/`pos_y_spin` disparavam `valueChanged` a cada incremento/dígito sem limites do mapa (`0..9999`), sobrescrevendo e apagando outros eventos existentes no caminho.
   - Edições pendentes em `QLineEdit` sem perda de foco não eram sincronizadas ao acionar ações da toolbar (`NoFocus`), como **Teste Rápido**.
6. **Bugs em Camada de Colisão e exclusão mútua de modos (`010`):**
   - Alternar entre **Modo Eventos** e **Editar Colisão** desmarcava o estado interno no canvas, mas deixava ambos os botões `QAction` marcados simultaneamente na toolbar.
   - Edições na matriz `colisao` não registravam entradas no `UndoRedoStack` (`Ctrl+Z` desfazia tiles visuais antigos em vez da colisão recém-pintada), `Shift + Borracha` não apagava colisão em retângulo e `_ensure_collision_matrix` não validava a largura das linhas.
7. **Lacunas em Ferramentas de Desenho, Borracha e Qualidade de Vida (`006`, `011`, `012`):**
   - **Copiar/Colar região sem interface:** `copy_region_to_clipboard` e `paste_clipboard_at` existiam apenas como métodos Python órfãos, sem ferramenta de seleção retangular nem atalhos `Ctrl+C`/`Ctrl+V` ou ações na UI.
   - **Autotile ignorado no arraste:** `MapCanvas.mouseMoveEvent` chamava `apply_pencil` puro mesmo com `autotile_enabled=True`.
   - **Falhas de interação por mouse e teclado:** arrastes rápidos pulavam células intermediárias (falta de interpolação de Bresenham); soltar o mouse 1px fora da borda cancelava retângulo/círculo/`Shift`+borracha em vez de limitar à borda; previews retangulares ligavam centros de tiles em vez das bordas reais das células; `Espaço + arraste` falhava quando o foco estava na paleta/camadas; e atalhos `G/B/E/F/Ctrl+Z/Ctrl+Y` não respondiam a `KeyPress` direto em janelas não ativas (`pytest-qt`).

## Escopo
- **Entra:** Correção integral dos bugs acima em `core/`, `runtime/` e `editor/`, criação dos pontos de entrada `runtime/__main__.py` e `editor/__main__.py`, atualização pontual das specs vivas esclarecidas e fortalecimento da suíte `tests/` com simulação real de usuário (`pytest-qt` e subprocesso/loop headless do `runtime`).
- **Fica fora:** Novas funcionalidades de gameplay não previstas nas mudanças `001`–`012` (ex.: sistema de batalha, áudio ou múltiplos mapas encadeados) e alterações incompatíveis nos schemas JSON existentes.

## Critérios de Aceite (WHEN/THEN)
- **WHEN** o usuário abre `EditorMainWindow()` padrão e aciona **Redimensionar Mapa** (expandindo ou reduzindo), **THEN** o mapa permanece válido no schema, `canvas`, `minimap`, `layer_panel`, `event_inspector` e barras de rolagem sincronizam imediatamente e `Ctrl+Z` / `Ctrl+Y` desfazem/refazem o redimensionamento.
- **WHEN** um mapa é criado com `create_map()` ou `EditorMainWindow()`, **THEN** `tileset_padrao.png` é carregado sem cair em fallback indevido na paleta, no canvas e no runtime.
- **WHEN** o usuário usa ferramentas de pincel (com ou sem autotile), borracha contínua, `Shift` + borracha, retângulo, círculo, seleção + `Ctrl+C`/`Ctrl+V` ou modo colisão via eventos reais de mouse e teclado, **THEN** todas as células (inclusive em arrastes rápidos ou até a borda) são aplicadas e revertidas corretamente em lote único no histórico.
- **WHEN** o usuário aciona **Teste Rápido**, **THEN** `python -m runtime` executa de fato em modo headless/isolado carregando o mapa e as variáveis salvos sem erro.
