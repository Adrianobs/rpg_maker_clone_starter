# Backlog do Projeto

Registro de próximas mudanças planejadas em formato flexível (intenção e escopo inicial, separado das especificações formais em `changes/`).

---

## 1. 006-polimento-ferramentas-canvas (Concluído)
- **Tipo / Capacidades:** `MODIFIED` em `editor_interface` / `ferramentas_desenho`
- **Pincel por arraste:** Ao usar a ferramenta pincel, permitir pressionar o botão esquerdo do mouse e arrastar para desenhar continuamente (não apenas por clique individual), mantendo o traço como uma única operação no histórico de undo/redo.
- **Pré-visualização de quadrado e círculo:** Exibir contorno/preview dinâmico durante o arraste ao usar as ferramentas de retângulo e círculo antes de soltar o mouse (seguindo o padrão já existente de triângulo e polígono).

---

## 2. 007-redimensionar-mapa (Concluído)
- **Tipo / Capacidades:** `ADDED` em `core_dados` + `editor_interface`
- **Alterar tamanho do mapa:** Adicionar função em `core/map_data.py` para redimensionar as 5 camadas (preenchendo com `-1` ao expandir e recortando ao reduzir) e adicionar opção/diálogo na interface do editor para o usuário alterar largura e altura do mapa ativo.

---

## 3. 008-tileset-imagem-png (Concluído)
- **Tipo / Capacidades:** `ADDED` em `editor_interface` + `runtime_navegacao` + `schemas/`
- **Tileset visual em PNG estilo RPG Maker XP:** Permitir carregar uma imagem PNG real com largura fixa em múltiplos de `tamanho_tile` (ex.: 8 ou 10 tiles) e altura dinâmica/infinita (desde que seja múltipla de `tamanho_tile`), com barra de rolagem na paleta do editor.
- **Renderização unificada:** Exibir os recortes reais da imagem na paleta do editor, no canvas do editor e na renderização do runtime (`pygame-ce`).
- **Asset inicial:** Gerar via script Python um `assets/tilesets/tileset_padrao.png` simples (grama, água, parede, pedra, piso, árvore) para testes imediatos sem precisar desenhar manualmente.

---

## 4. 009-editar-eventos (Concluído)
- **Tipo / Capacidades:** `ADDED` / `MODIFIED` em `editor_interface`
- **Edição de eventos existentes:** Permitir selecionar, reabrir e editar propriedades, páginas condicionais e comandos de eventos já criados no mapa (na `004` o foco foi criação/sobreposição básica).

---

## 5. 010-camada-de-colisao-e-profundidade (Concluído)
- **Tipo / Capacidades:** `ADDED` / `MODIFIED` em `core_dados` + `editor_interface` + `runtime_navegacao` + `schemas/`
- **Camada dedicada de colisão:** Adicionar uma camada/overlay lógica e visual de colisão (`passavel` / `bloqueado`) no editor, pintável com lápis/borracha/retângulo (ex.: overlay vermelho semitransparente no editor, invisível no jogo), lida diretamente por `runtime/collision.py`.
- **Padrão de profundidade das 5 camadas:** Definir por padrão 2 camadas `abaixo_jogador`, 1 na mesma altura do jogador (Y-sort/eventos) e 2 `acima_jogador`.

---

## 6. 011-qualidade-de-vida-editor (Concluído)
- **Tipo / Capacidades:** `ADDED` / `MODIFIED` em `editor_interface` + `ferramentas_desenho`
- **Conta-gotas (Eyedropper):** Clicar com o botão direito (ou Alt + clique) em um tile no mapa copia aquele tile para o pincel automaticamente.
- **Zoom e Pan no Canvas:** Zoom com `Ctrl + roda do mouse` e navegação arrastando a câmera com o botão do meio do mouse ou `Espaço + arraste`.
- **Grade e atalhos de teclado:** Tecla `G` para mostrar/esconder a grade de tiles, `B` para pincel, `E` para borracha, `F` para balde, `Ctrl+Z` / `Ctrl+Y` para desfazer/refazer.
- **Minimapa / Visão geral:** Painel ou miniatura mostrando o mapa inteiro com um retângulo indicando a área visível atual.
- **Copiar e colar região:** Seleção retangular no mapa para copiar estruturas prontas em múltiplas camadas e carimbar em outro local.
- **Autotile simples (bordas automáticas):** Modo opcional em que o editor seleciona automaticamente cantos e bordas conforme os tiles vizinhos ao pintar grama, água ou estrada.

---

## 7. 012-borracha-por-arraste (Concluído)
- **Tipo / Capacidades:** `MODIFIED` em `editor_interface` / `ferramentas_desenho`
- **Borracha contínua por arraste:** Ao usar a ferramenta borracha, permitir pressionar o botão esquerdo do mouse e arrastar sobre o canvas para apagar tiles continuamente (não apenas por clique individual), ignorando células repetidas e agrupando todo o traço em uma única operação no histórico de undo/redo (seguindo o mesmo padrão do pincel).
- **Apagar em retângulo com Shift:** Ao segurar `Shift` enquanto usa a borracha, permitir arrastar para selecionar uma área retangular (com preview/contorno dinâmico durante o arraste) e apagar todos os tiles da camada ativa dentro desse retângulo ao soltar o botão esquerdo, também como uma única operação no histórico de undo/redo.

---

## 8. 014-redesign-interface-barra-unica (Concluído)
- **Tipo / Capacidades:** `MODIFIED` em `editor_interface`
- **Toolbar com ícones:** Substituir os botões de texto longo das ferramentas de edição (pincel, borracha, balde, retângulo, círculo, triângulo, polígono, seleção, desfazer/refazer, etc.) por uma barra superior com ícones limpos e tooltips descritivos.
- **Remoção da barra lateral direita:** Consolidar todos os elementos que hoje ficam na barra direita (Camadas, Minimap, Inspetor de Propriedades) dentro da **barra lateral esquerda**.
- **Divisórias redimensionáveis e minimizáveis:** Usar splitters/seções colapsáveis na barra esquerda para permitir redimensionar a altura entre os painéis (Paleta de Tileset, Árvore de Mapas, Camadas, Minimap, Inspetor) e minimizar/expandir cada seção individualmente.
- **Inspetor de eventos contextual:** As propriedades do evento (ID, sprite, posição, direção, rota de movimento, páginas condicionais) só devem ficar visíveis quando um evento estiver selecionado. Ao trocar de camada ou clicar em um tile vazio, o inspetor de evento deve ser ocultado automaticamente.

---

## 9. 015-arvore-de-mapas-e-tilesets-tematicos (Concluído)
- **Tipo / Capacidades:** `ADDED` / `MODIFIED` em `core_dados` + `editor_interface` + `schemas/`
- **Árvore hierárquica de mapas:** Adicionar uma visão em árvore (macro e micro regiões, permitindo mapas "dentro" de outros mapas) na barra lateral esquerda, logo abaixo da paleta de tiles, com divisória redimensionável e opção de minimizar ambos.
- **Menu de contexto nos mapas (botão direito):** Ao clicar com o botão direito em um mapa na árvore, exibir menu com opções para configurar o mapa — incluindo **tamanho (largura/altura)**, **qual tileset será utilizado** e **qual folha de autotile será associada** (em vez de um botão global na toolbar).
- **Tilesets temáticos por imagem PNG:** Cada mapa passa a referenciar imagens PNG próprias/temáticas (ex.: floresta, castelo, caverna), evitando um único arquivo de tileset gigante para o jogo inteiro.

---

## 10. 016-ux-eventos-context-menu (Concluído)
- **Tipo / Capacidades:** `MODIFIED` em `editor_interface`
- **Criação explícita de eventos:** Na camada de eventos, um evento só deve ser criado ao dar **duplo clique** em uma célula vazia ou ao clicar com o **botão direito** na célula vazia e escolher *"Novo Evento"*. Cliques simples não criam eventos.
- **Deleção e atalhos:** Permitir deletar o evento selecionado pressionando a tecla `Delete` ou clicando com o botão direito → *"Deletar"*.
- **Menu de contexto em evento existente:** Ao clicar com o botão direito sobre um evento já criado, exibir opções úteis como *"Editar"*, *"Copiar"*, *"Duplicar"* e *"Deletar"* (além de *"Colar"* em células vazias).

---

## 11. 017-paleta-colisao-direcional (Concluído)
- **Tipo / Capacidades:** `MODIFIED` em `editor_interface` + `runtime_navegacao` + `core_dados`
- **Paleta dedicada no modo Editar Colisão:** Ao ativar o modo `Editar Colisão`, substituir os tiles da barra lateral esquerda por ícones/tiles dedicados representando todas as possibilidades de movimentação e passagem (livre, bloqueio total, passagem unidirecional/bidirecional nas 4 direções combinadas — cima, baixo, esquerda, direita — e níveis de camada/bloqueio como `LVL 0`, `LVL 1`, `LVL BLK`), seguindo o padrão visual de setas e pontos.

---

## 12. 018-padrao-64x64-autotile-infinito-e-assets (Concluído)
- **Tipo / Capacidades:** `MODIFIED` em `core_dados` + `editor_interface` + `runtime_navegacao` + `schemas/` + `assets/`
- **Padronização para 64×64:** Adaptar o projeto inteiro (`tamanho_tile_padrao`, criação de mapas, canvas do editor, paleta de tileset, minimapa, runtime e script gerador de assets) para operar com tiles de **64×64 pixels** como padrão.
- **Folha de autotile infinita na vertical e correção da lógica:** Separar os autotiles dos tiles comuns em uma **folha de autotile própria**, seguindo a mesma lógica do tileset (largura horizontal fixa e altura dinâmica/infinita na vertical para empilhar quantos conjuntos de terreno quiser). Corrigir a lógica de autotile no editor/runtime para aplicar bitmask/bordas apenas dentro do bloco do mesmo terreno selecionado (sem puxar tiles vizinhos de outros tipos ao desenhar linhas ou retângulos).
- **PNG RGBA com transparência real:** Garantir que todos os tilesets e folhas de autotile com elementos de sobreposição (árvores, arbustos, montanhas, cercas, telhados, decorações) sejam salvos em PNG com canal alfa (transparência real) e renderizados respeitando a transparência tanto no editor quanto no runtime.
- **Gerador de tilesets e autotiles 64×64 detalhado:** Atualizar o script gerador para produzir assets de teste mais detalhados em 64×64 (com sombreamento, textura, bordas orgânicas e transparência RGBA), gerando ao menos um tileset temático (pisos variados, muros, telhados, árvores, montanhas e decorações com fundo transparente) e uma folha de autotile dedicada (blocos completos de grama, água com borda orgânica, estrada de terra e parede/telhado).

---

## 13. 019-estabilizacao-sincronizacao-e-runtime (Concluído)
- **Tipo / Capacidades:** `MODIFIED` em `editor_interface` + `runtime_navegacao` + `core_dados`
- **Sincronização de estado do mapa ativo:** Garantir que `self.maps[self.active_map_id]` nunca fique dessincronizado de `canvas.map_data` (evitando perda de edições ao abrir `configure_map`), isolar/limpar `canvas.history` em `switch_active_map()` e invocar `event_inspector.flush_pending_edits()` antes de trocar/redimensionar/reconfigurar mapas.
- **Preservação de `tileset_path` e `autotile_path`:** Não sobrescrever `tileset_path` temático ao sair do modo Editar Colisão, em `_reload_tileset_if_needed()` (undo/redo) ou em `load_tileset_file()`.
- **Limpeza de seleção de evento:** Limpar `canvas.selected_event_cell` ao trocar de camada ou sair do Modo Eventos, evitando deleção de evento oculto via tecla `Delete`.
- **Colisão direcional real no runtime:** Conectar `move_with_map_collision` em `runtime/__main__.py` e atualizar `_find_spawn_position` para aceitar células passáveis (`0`, `LVL_0` / direcionais), não apenas `== 0`.
- **Segurança no autotile legado:** Evitar que `Autotile` ligado com tile comum `0..31` selecionado caia na faixa legada `TERRAIN_BASE_TILE_IDS` e corrompa o tileset comum.
- **Limpeza de dívida técnica:** Remover ações/diálogos legados redundantes se não forem mais necessários (ou unificar com `MapConfigDialog`) e consolidar duplicações de `DEFAULT_LAYER_SPECS` e resolução de caminhos relativos de PNG.

---

## 14. 020-volta-para-32x32 (Concluído)
- **Tipo / Capacidades:** `MODIFIED` em `core_dados` + `editor_interface` + `runtime_navegacao` + `assets/`
- **Retorno para 32×32:** Alterar `DEFAULT_TILE_SIZE` de `64` para `32` em todo o projeto (`core/`, `editor/`, `runtime/`, `schemas/` e `scripts/generate_default_tileset.py`), garantindo que novos mapas, canvas, paleta, minimapa, colisão e runtime operem em **32×32** como padrão.
- **Regeneração dos assets em 32×32:** Atualizar `scripts/generate_default_tileset.py` e regenerar os PNGs RGBA (`tileset_padrao.png` e `autotile_padrao.png`) na resolução 32×32.

---

## 15. 021-polimento-layout-editor (Concluído)
- **Tipo / Capacidades:** `MODIFIED` em `editor_interface`
- **Contraste dos ícones inativos:** Aumentar o contraste/cor dos ícones inativos da barra de ferramentas superior (ex.: cinza claro `#D0D7DE`) para que fiquem legíveis sobre o fundo escuro.
- **Paleta de tiles responsiva (wrap vertical):** Calcular dinamicamente quantas colunas de tiles cabem na largura atual da barra lateral esquerda e quebrar os tiles para baixo (rolagem apenas vertical, nunca expandindo horizontalmente).
- **Camadas em ícones acima dos tiles:** Mover o seletor de camadas para logo acima da paleta de tiles e substituí-lo por uma barra horizontal compacta com **7 ícones** (5 camadas + ícone da camada de Eventos + ícone da camada de Colisão), com tooltips.
- **Inspetor de eventos totalmente oculto:** Garantir que o painel do Inspetor de Eventos fique totalmente oculto/colapsado (sem ocupar espaço vertical na barra) quando nenhum evento estiver selecionado.

---

## 16. 022-motor-autotile-e-ferramentas (Concluído)
- **Tipo / Capacidades:** `MODIFIED` em `core_dados` + `ferramentas_desenho` + `editor_interface`
- **Borracha recalculando vizinhos:** Ao apagar um tile de autotile com a borracha, recalcular automaticamente o bitmask dos vizinhos ortogonais e diagonais afetados.
- **Ferramentas de forma em lote:** Nas ferramentas geométricas (círculo, retângulo, triângulo, polígono), rasterizar todos os tiles da forma primeiro e depois recalcular o bitmask de todos os tiles desenhados e seus vizinhos, evitando visual de "vários cliques isolados".
- **Suporte a bordas/cantos diagonais:** Evoluir o cálculo de bitmask de autotile para considerar vizinhança diagonal/cantos internos quando dois tiles do mesmo terreno se tocam pela quina.

---

## 17. 023-paleta-unificada-e-gerador-autotiles (Concluído)
- **Tipo / Capacidades:** `MODIFIED` em `editor_interface` + `core_dados` + `assets/`
- **Paleta unificada (Autotiles primeiro, Fixos depois):** Unificar a seleção de autotiles e tiles comuns em uma única paleta contínua: exibir primeiro **1 ícone representante por terreno de autotile** (sem listar os 16 blocos internos repetidos do bitmask) e, logo abaixo, os tiles fixos.
- **Reorganização do gerador Python (`scripts/generate_default_tileset.py`):** Concentrar na folha de autotile os terrenos e vegetações que se beneficiam de conexão/variação (grama, água, areia, terra, estradas, paredes, telhados, árvores, arbustos, flores), deixando nos tiles fixos apenas objetos únicos (portas, baús, janelas, móveis, chaminés e decorações pontuais), tudo em PNG RGBA com transparência real.

---

## 18. 024-gerador-tiles-transicao-e-cli (Concluído)
- **Tipo / Capacidades:** `MODIFIED` em `core_dados` (`scripts/generate_default_tileset.py` + `assets/tilesets/`)
- **Transição estilo RPG Maker nos autotiles de terreno:** Substituir a transparência nas bordas externas dos autotiles de terreno base por transição suave/orgânica universal com textura complementar (mantendo transparência RGBA real apenas em objetos únicos e elementos de sobreposição como copas de árvores, cercas, trilhos e telhados).
- **Novos autotiles estruturais:** Garantir na folha `autotile_padrao.png` (32×32) autotiles para pisos (grama, terra, pedra/estrada, água, areia, etc.), paredes, telhados, cercas, trilhos de trem e variações de cenário/vegetação.
- **CLI configurável e alta variedade procedural:** Adicionar `argparse` (`--tiles`, `--autotiles`, `--seed`, `--output-dir`) suportando de volumes pequenos (ex.: `10`, `15`) até grandes (ex.: `400`), com geração procedural/paramétrica de alta variedade visual sem blocos idênticos repetidos.
- **Testes unitários:** Expandir `tests/unit/test_tileset_generator.py` cobrindo CLI com múltiplos tamanhos, dimensões 32×32 RGBA, presença das categorias estruturais, ausência de borda totalmente transparente nos terrenos base e variedade de pixels/hashes.

---

## 19. 025-correcao-balde-autotile-em-lote (Concluído)
- **Tipo / Capacidades:** `MODIFIED` em `core_dados` + `ferramentas_desenho` + `editor_interface`
- **Flood fill (balde) em lote para autotiles:** Corrigir a ferramenta Balde (`apply_bucket`) para que, ao preencher uma área com autotile, primeiro preencha toda a região conectada na matriz lógica (sem tratar cada célula como um clique isolado) e **só depois** recalcule o bitmask de todas as células preenchidas e de seus vizinhos em uma única operação no histórico (`UndoRedoStack`).

---

## 20. 026-geometria-hexagonal-isometrica
- **Tipo / Capacidades:** `MODIFIED` em `core_dados` + `ferramentas_desenho` + `runtime_navegacao` + `schemas/`
- **Projeção hex map levemente isométrica:** Criar módulo puro de geometria hexagonal em `core/` (ex.: `core/hex_grid.py`) usando coordenadas *offset/axial* (`q, r`) com projeção **levemente isométrica** (eixo Y achatado, ex.: fator ~`0.65`–`0.75`), fornecendo funções puras de:
  - conversão `grid_to_screen(q, r)` e `screen_to_grid(x, y)` (picking preciso de mouse);
  - cálculo dos 6 vizinhos hexagonais (`get_neighbors(q, r)`) e distância;
  - geração dos 6 vértices do polígono hexágono achatado para renderização e grade.
- **Adaptação das ferramentas geométricas:** Adaptar `apply_bucket`, `apply_rectangle`/área, `apply_circle`, `apply_triangle` e `apply_polygon` para operar sobre vizinhança de 6 lados em grade hexagonal.
- **Compatibilidade no schema:** Adicionar opção/metadado de tipo de grade (`"hex_iso"`) em `schemas/map.schema.json` mantendo compatibilidade retroativa com mapas existentes.

---

## 21. 027-autotile-hexagonal-e-assets
- **Tipo / Capacidades:** `MODIFIED` em `core_dados` + `editor_interface` + `runtime_navegacao` + `assets/`
- **Bitmask hexagonal de 6 vizinhos:** Evoluir `core/autotile.py` para suportar bitmask de **6 arestas** (uma por vizinho hexagonal), calculando bordas/transições em lote para pincel, borracha, formas e balde.
- **Gerador de tiles/autotiles hexagonais isométricos:** Atualizar `scripts/generate_default_tileset.py` para gerar tiles hexagonais levemente isométricos (em PNG RGBA com transparência real, recorte hexagonal limpo e opcionalmente leve espessura/relevo na base) para terrenos (grama, água, areia, terra, estrada, pedra) e objetos fixos adaptados à perspectiva.

---

## 22. 028-canvas-editor-e-runtime-hex-iso
- **Tipo / Capacidades:** `MODIFIED` em `editor_interface` + `runtime_navegacao`
- **Renderização e picking hexagonal no Editor:** Adaptar `editor/map_canvas.py` e `editor/minimap.py` para desenhar a grade, os tiles, os overlays de colisão e eventos em formato **hexágono levemente isométrico**, respeitando ordem de profundidade (Y-sort / linha a linha) e usando `screen_to_grid` para clique, arraste, preview de formas e conta-gotas.
- **Navegação e colisão no Runtime:** Adaptar `runtime/` (`renderer.py`, `collision.py`, `__main__.py`) para renderizar o mapa hexagonal levemente isométrico, posicionar/mover o jogador em coordenadas contínuas com câmera suave e validar colisão contra as células hexagonais.
