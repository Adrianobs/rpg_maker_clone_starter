# Proposta: Tileset Visual em PNG estilo RPG Maker XP (`008-tileset-imagem-png`)

## Contexto e Motivação
Atualmente, o editor e o runtime operam apenas com referências numéricas (`tile_id`) e representações simplificadas, sem um tileset real em imagem PNG. Conforme o item 008 de `docs/BACKLOG.md`, é necessário introduzir suporte a tilesets em imagem PNG no formato vertical estilo RPG Maker XP (largura fixa em múltiplos de `tamanho_tile` e altura dinâmica/múltipla de `tamanho_tile`), unificando a renderização entre a paleta do editor, o canvas do editor e o motor `runtime/` (`pygame-ce`).

Para permitir testes imediatos sem exigir desenho manual de assets, também será fornecido um script utilitário em Python capaz de gerar `assets/tilesets/tileset_padrao.png` com tiles básicos e reconhecíveis.

## Objetivo
1. Fornecer um gerador em Python que crie `assets/tilesets/tileset_padrao.png` com largura fixa em múltiplos de `tamanho_tile` (ex.: 8 colunas de 32px = 256px) e altura múltipla de `tamanho_tile`, contendo tiles reconhecíveis (grama, água, parede, pedra, piso de madeira, árvore, etc.).
2. Implementar lógica pura de validação de dimensões e cálculo de recorte por índice (`col = tile_id % cols`, `row = tile_id // cols`) no `core/`.
3. Exibir os recortes reais do PNG na paleta do editor (com barra de rolagem vertical) e no canvas do editor, com fallback seguro quando a imagem não existir.
4. Carregar e fatiar o mesmo PNG no `runtime/` (`pygame-ce`) para renderizar as 5 camadas com os tiles reais, com fallback seguro em modo headless ou na ausência do arquivo.
5. Garantir cobertura de testes unitários/integração e de interface (`pytest-qt`).

## Escopo
- **Incluído:**
  - Script gerador de `assets/tilesets/tileset_padrao.png` (`scripts/generate_default_tileset.py`).
  - Módulo/utilitário puro em `core/` para cálculo de recorte de tileset e validação de dimensões múltiplas de `tamanho_tile`.
  - Atualização de `editor/` para carregar o PNG na paleta com rolagem vertical e desenhar os tiles reais no canvas (com fallback seguro).
  - Atualização de `runtime/` (`pygame-ce`) para carregar, fatiar e renderizar o PNG nas 5 camadas (com fallback seguro em modo headless/sem arquivo).
  - Testes em `tests/unit/`, `tests/integration/` e `tests/ui/`.
- **Excluído:**
  - Autotile / bordas automáticas (planejado para `011-qualidade-de-vida-editor`).
  - Camada dedicada de colisão (planejada para `010-camada-de-colisao-e-profundidade`).
  - Edição de eventos existentes (planejada para `009-editar-eventos`).
  - Alteração obrigatória de `schemas/map.schema.json` (o campo `tileset_id` já existe no schema e será preservado como referência).

## Critérios de Sucesso
- `assets/tilesets/tileset_padrao.png` é gerado de forma reproduzível via script Python com dimensões múltiplas de `tamanho_tile`.
- O fatiamento de tiles funciona para qualquer altura múltipla de `tamanho_tile` (tileset vertical estilo RPG Maker XP).
- Paleta e canvas no `editor/` exibem tiles reais do PNG com rolagem vertical na paleta e fallback visual seguro se o arquivo faltar.
- O `runtime/` renderiza as 5 camadas com os tiles reais e opera sem falhas em modo headless ou sem arquivo PNG.
- `<PYTHON_VENV> scripts/verify_all.py` passa sem erros (`check_architecture.py`, `ruff check .` e `pytest`).
