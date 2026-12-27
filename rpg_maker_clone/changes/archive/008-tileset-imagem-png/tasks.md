# Tarefas: Tileset Visual em PNG (`008-tileset-imagem-png`)

## 1. Script gerador e asset inicial
- [ ] 1.1 Criar `scripts/generate_default_tileset.py` para gerar `assets/tilesets/tileset_padrao.png` com largura fixa (8 colunas × 32px = 256px) e altura múltipla de 32px, contendo tiles reconhecíveis (grama, água, parede, pedra, piso de madeira, árvore, etc.).
- [ ] 1.2 Executar `scripts/generate_default_tileset.py` e confirmar a criação de `assets/tilesets/tileset_padrao.png` com dimensões válidas.

## 2. Lógica pura de tileset em `core/`
- [ ] 2.1 Criar `core/tileset.py` com validação de dimensões múltiplas de `tamanho_tile`, cálculo de `cols`/`rows`/`total_tiles`, cálculo de recorte (`col = tile_id % cols`, `row = tile_id // cols`) e resolução de caminho via `pathlib.Path`.
- [ ] 2.2 Garantir que `core/tileset.py` não importe `PySide6` nem `pygame`.

## 3. Paleta e Canvas no `editor/`
- [ ] 3.1 Atualizar/criar a paleta de tileset em `editor/` para carregar o PNG, fatiar os tiles com cache e exibi-los com barra de rolagem vertical (`QScrollArea`), com fallback seguro caso o arquivo não exista.
- [ ] 3.2 Atualizar o canvas do editor para desenhar os recortes reais do PNG nas 5 camadas (respeitando visibilidade e opacidade) com fallback seguro.
- [ ] 3.3 Integrar o carregamento do tileset na janela principal do editor usando o `tileset_id` do mapa ativo.

## 4. Renderização no `runtime/` (`pygame-ce`)
- [ ] 4.1 Criar `runtime/tileset.py` para carregar e fatiar o PNG com `pygame-ce` (com suporte seguro a modo headless e fallback quando o arquivo não existir).
- [ ] 4.2 Atualizar o renderizador em `runtime/` para desenhar as 5 camadas (`abaixo_jogador` e `acima_jogador`) utilizando os tiles reais fatiados.

## 5. Testes
- [ ] 5.1 Criar `tests/unit/test_tileset.py` cobrindo validação de dimensões múltiplas, cálculo de recorte por índice, `tile_id` inválido e resolução de caminho.
- [ ] 5.2 Criar `tests/integration/test_runtime_tileset.py` cobrindo carregamento headless no `pygame-ce`, fatiamento e fallback sem arquivo PNG.
- [ ] 5.3 Criar `tests/ui/test_tileset_palette_ui.py` com `pytest-qt` cobrindo exibição com rolagem vertical, seleção de tile e fallback sem arquivo PNG.

## 6. Verificação final
- [ ] 6.1 Executar `<PYTHON_VENV> scripts/verify_all.py` e confirmar que `check_architecture.py`, `ruff check .` e `pytest` passam sem erros.
