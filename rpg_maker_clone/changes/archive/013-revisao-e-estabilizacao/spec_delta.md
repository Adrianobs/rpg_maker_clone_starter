# Spec Delta: 013-revisao-e-estabilizacao

## Cenários de Regressão (WHEN / THEN)

### 1. Redimensionamento de Mapa e Sincronização de Estado (`007`)
- **WHEN** o usuário abre `EditorMainWindow()` com o mapa padrão (sem passar `map_data` externo) e confirma o diálogo **Redimensionar Mapa** para novas dimensões válidas
  **THEN** o redimensionamento não levanta `ValidationError`, preserva a referência do dicionário `map_data`, atualiza `canvas` (`sizeHint`/`minimumSize`), `minimap` (`map_data` e `viewport_rect`), `layer_panel` e limites de posição do `event_inspector`.
- **WHEN** um mapa contendo eventos dentro e fora da nova área é reduzido via `resize_map` e o usuário aciona `Ctrl+Z` seguido de `Ctrl+Y` no editor
  **THEN** ao reduzir apenas eventos dentro de `[0..nova_largura-1, 0..nova_altura-1]` permanecem (limpando seleção inválida no inspetor), `Ctrl+Z` restaura integralmente dimensões, tiles recortados, colisão e eventos anteriores, e `Ctrl+Y` reaplica o redimensionamento.

### 2. Sincronização de Camadas e Minimapa com `QScrollArea` (`003`, `011`)
- **WHEN** o usuário oculta uma camada, altera sua opacidade ou ativa a trava no `LayerPanel`
  **THEN** `map_data["camadas"][idx]` reflete imediatamente `visivel`, `opacidade` e `travada`, e o `MinimapWidget` deixa de desenhar camadas ocultas.
- **WHEN** o usuário aplica zoom (`Ctrl + roda do mouse`) de modo que o mapa exceda a viewport do `QScrollArea` e move as barras de rolagem ou faz pan (`Botão do Meio` ou `Espaço + arraste`)
  **THEN** `minimap.viewport_rect` reduz proporcionalmente (`width < 1.0` ou `height < 1.0`) e desloca `(x, y)` acompanhando a área realmente visível.

### 3. Carregamento Unificado de Tileset PNG (`008`)
- **WHEN** um mapa novo é criado via `create_map()` ou `EditorMainWindow()` e exibido no editor e no runtime
  **THEN** `tileset_id` aponta para `"tileset_padrao"`, `TilesetPalette`, `MapCanvas` e `RuntimeTileset` carregam `assets/tilesets/tileset_padrao.png` com `is_fallback == False`, e clicar em um tile na paleta via mouse seleciona o recorte PNG real para pintura no canvas.
- **WHEN** um novo tileset PNG menor é carregado no editor enquanto um `tile_id` alto estava selecionado
  **THEN** paleta e canvas recarregam o PNG em conjunto e reajustam `active_tile_id` para `0` emitindo `tile_selected`.

### 4. Execução Real do Subprocesso no Teste Rápido (`005`, `008`, `010`)
- **WHEN** o usuário edita tiles, colisão, variáveis e um evento no editor e aciona `python -m runtime --map <map.json> --variables <vars.json> --max-frames 3` (fluxo do **Teste Rápido** com `SDL_VIDEODRIVER=dummy`)
  **THEN** o subprocesso `runtime` inicializa sem erro, valida/carrega o JSON UTF-8, renderiza as 5 camadas com `RuntimeTileset` e encerra com código de saída `0`.

### 5. Seleção e Edição Segura de Eventos In-Place (`004`, `009`)
- **WHEN** nenhum evento está selecionado ao abrir o editor
  **THEN** o `EventInspector` na janela principal permanece desabilitado e não injeta eventos fantasmas em `(0, 0)` no `map_data["eventos"]`.
- **WHEN** dois eventos existem em `(1, 2)` e `(2, 2)` e o usuário tenta mover o evento `(1, 2)` para `(2, 2)` ou edita campos de texto no inspetor antes de acionar **Teste Rápido**
  **THEN** o evento existente em `(2, 2)` não é sobrescrito/apagado, os spinboxes respeitam os limites do mapa e edições pendentes nos campos do inspetor são sincronizadas antes de salvar.

### 6. Modo Editar Colisão com Exclusão Mútua e Histórico (`010`)
- **WHEN** o usuário alterna entre **Modo Eventos** e **Editar Colisão** na barra de ferramentas
  **THEN** os botões `event_mode_action` e `collision_mode_action` nunca ficam marcados simultaneamente.
- **WHEN** o usuário pinta colisão com lápis/retângulo e apaga com borracha ou `Shift + borracha` retangular e aciona `Ctrl+Z` / `Ctrl+Y`
  **THEN** as alterações em `map_data["colisao"]` são desfeitas e refeitas em lote sem alterar `map_data["camadas"]`.

### 7. Ferramentas por Arraste, Autotile, Seleção Copiar/Colar e Atalhos Reais (`006`, `011`, `012`)
- **WHEN** o usuário arrasta rapidamente o pincel (com ou sem **Autotile**) ou a borracha saltando células entre dois eventos `mouseMove`
  **THEN** todas as células na linha entre os pontos são preenchidas/apagadas continuamente (recalculando autotile dos vizinhos quando ativo) e revertidas por um único `Ctrl+Z`.
- **WHEN** o usuário arrasta retângulo, círculo ou `Shift + borracha` até além da borda do canvas e solta o botão
  **THEN** a forma é confirmada até a célula limite da borda do mapa em vez de ser cancelada.
- **WHEN** o usuário seleciona a ferramenta **Seleção**, arrasta sobre uma região com tiles em múltiplas camadas, pressiona `Ctrl+C`, posiciona na célula destino e pressiona `Ctrl+V`
  **THEN** a estrutura multicamada é colada respeitando camadas travadas e limites do mapa e um único `Ctrl+Z` desfaz toda a colagem.
- **WHEN** o usuário pressiona `G`, `B`, `E`, `F`, `Ctrl+Z`, `Ctrl+Y` com foco no canvas (via `qtbot.keyClick`) ou digita letras `b`, `e`, `f`, `g` dentro de um `QLineEdit` do `EventInspector`
  **THEN** os atalhos acionam as ferramentas/grade/histórico no canvas, mas não roubam caracteres nem trocam de ferramenta durante a digitação em campos de texto.
