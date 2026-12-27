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
