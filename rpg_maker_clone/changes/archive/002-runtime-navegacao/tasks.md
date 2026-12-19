# Tasks 002: Runtime de Navegação

Cada tarefa deve ser executada em uma sessão pequena e independente.

## Tarefa 1: Loop principal com passo fixo
- Criar `runtime/loop.py` com controle de passo fixo (`fixed timestep`), cálculo de `delta time` (`dt`) e separação entre `update(dt)` e `render(surface)`.
- Validar:
  - `<PYTHON_VENV> scripts/check_architecture.py`
  - `<PYTHON_VENV> -m ruff check .`

## Tarefa 2: Movimento em 8 direções com normalização diagonal
- Criar `runtime/movement.py` com coordenadas em ponto flutuante, leitura de vetor de direção em 8 direções e normalização diagonal.
- Validar:
  - `<PYTHON_VENV> scripts/check_architecture.py`
  - `<PYTHON_VENV> -m ruff check .`

## Tarefa 3: Colisão contínua por caixa delimitadora (AABB)
- Criar `runtime/collision.py` com verificação e resolução contínua por `AABB` contra tiles sólidos e eventos bloqueantes.
- Integrar com `runtime/movement.py` para impedir tunelamento e permitir deslizamento em eixos separados.
- Validar:
  - `<PYTHON_VENV> scripts/check_architecture.py`
  - `<PYTHON_VENV> -m ruff check .`

## Tarefa 4: Renderizador com ordenação vertical das 5 camadas
- Criar `runtime/renderer.py` renderizando camadas `abaixo_jogador` antes do jogador e camadas `acima_jogador` depois do jogador.
- Validar:
  - `<PYTHON_VENV> scripts/check_architecture.py`
  - `<PYTHON_VENV> -m ruff check .`

## Tarefa 5: Testes de integração headless
- Criar `tests/integration/test_runtime_navigation.py` rodando com `SDL_VIDEODRIVER=dummy`.
- Simular entrada de teclado virtual e validar:
  - posição final normalizada no movimento diagonal vs. ortogonal;
  - bloqueio de colisão contra tile sólido;
  - bloqueio de colisão contra evento bloqueante;
  - ordenação vertical `abaixo_jogador` e `acima_jogador`.
- Validar:
  - `set SDL_VIDEODRIVER=dummy && <PYTHON_VENV> -m pytest tests/unit tests/integration`
  - `<PYTHON_VENV> scripts/check_architecture.py`
  - `<PYTHON_VENV> -m ruff check .`
