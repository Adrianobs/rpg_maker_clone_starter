# Design: 010-camada-de-colisao-e-profundidade

## Arquitetura e Camadas

### 1. Contrato de Dados (`schemas/map.schema.json`)
- Adicionar `mesma_altura` ao enum de `posicao_vertical` das camadas:
  `["abaixo_jogador", "mesma_altura", "acima_jogador"]`.
- Adicionar propriedade opcional `colisao` no objeto raiz do mapa (não obrigatória em `required` para manter compatibilidade retroativa):
  - Tipo: `array` de `array` de `integer` (`minimum: 0`, `maximum: 1`), onde `0` = passável e `1` = bloqueado.

### 2. Core (`core/map_data.py`)
- Ao criar novos mapas, inicializar `posicao_vertical` das 5 camadas com:
  - Camada 0: `abaixo_jogador`
  - Camada 1: `abaixo_jogador`
  - Camada 2: `mesma_altura`
  - Camada 3: `acima_jogador`
  - Camada 4: `acima_jogador`
- Inicializar `colisao` como matriz `altura x largura` preenchida com `0` (passável).
- Em `resize_map(map_data, nova_largura, nova_altura)`:
  - Se `colisao` existir, redimensioná-la preservando a região comum `(0..min(w_old, w_new)-1, 0..min(h_old, h_new)-1)`, preenchendo novas células com `0` ao expandir e recortando ao reduzir.
  - Se `colisao` não existir, mantê-la ausente ou criar conforme padrão sem quebrar validação retroativa.

### 3. Editor (`editor/map_canvas.py`, `editor/main_window.py`)
- Adicionar modo `collision_mode: bool` em `MapCanvas` e ação checável **Editar Colisão** na barra de ferramentas de `EditorMainWindow`.
- Quando `collision_mode` estiver ativo:
  - Desativar `event_mode` ao alternar para colisão (e vice-versa).
  - Ferramentas suportadas na matriz `colisao`:
    - `pencil`: marca célula como bloqueada (`1`).
    - `eraser`: marca célula como passável (`0`).
    - `rectangle`: marca/preenche área retangular como bloqueada (`1`) ao soltar o arraste.
  - Nenhuma operação altera `map_data["camadas"]`.
  - No `paintEvent`, desenhar overlay vermelho semitransparente (`QColor(220, 40, 40, 110)`) sobre células onde `colisao[y][x] == 1`.

### 4. Runtime (`runtime/collision.py`, renderização de camadas no `runtime/`)
- Em `runtime/collision.py`:
  - Adicionar leitura opcional da matriz `map_data["colisao"]`, tratando células com valor `1` como sólidas/bloqueadas e `0` como passáveis.
  - Caso `colisao` não exista no mapa, manter comportamento retroativo sem erro.
- Na renderização de camadas:
  - Desenhar `abaixo_jogador` antes do jogador, `mesma_altura` na mesma etapa do jogador/eventos e `acima_jogador` depois do jogador.
  - Não desenhar nenhum overlay de colisão no `runtime/`.

## Arquivos a Tocar
- `schemas/map.schema.json`
- `core/map_data.py`
- `editor/map_canvas.py`
- `editor/main_window.py`
- `runtime/collision.py`
- `runtime/` (módulo responsável pela ordenação/renderização de camadas, se separado)
- `tests/unit/` (testes da matriz de colisão, validação de schema, redimensionamento e profundidade padrão)
- `tests/integration/` (testes de bloqueio/liberação usando `colisao` em modo headless)
- `tests/ui/` (testes `pytest-qt` do modo **Editar Colisão**, overlay e não alteração das camadas de tiles)
