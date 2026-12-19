# Proposal 002: Runtime de Navegação e Colisão

## Objetivo
Implementar o núcleo do motor de execução em `runtime/` usando `pygame-ce`, permitindo navegar um mapa de 5 camadas com movimento em 8 direções normalizado, colisão contínua contra tiles sólidos e eventos bloqueantes, ordenação vertical de camadas e suíte de testes de integração headless.

## Escopo
- Loop principal em `pygame-ce` com passo fixo (`fixed timestep`) e cálculo de `delta time` (`dt`).
- Movimento do jogador em 8 direções com coordenadas em ponto flutuante e normalização diagonal.
- Colisão contínua por caixa delimitadora (`AABB`) contra tiles sólidos e eventos bloqueantes, separando eixos X e Y para permitir deslizamento suave em paredes.
- Ordenação vertical das 5 camadas do mapa respeitando `abaixo_jogador` e `acima_jogador`.
- Testes automatizados de integração em modo headless (`SDL_VIDEODRIVER=dummy`) em `tests/integration/` simulando entrada de teclado virtual e validando normalização diagonal e bloqueio de colisão.

## Fora de escopo
- Interface gráfica do editor (`editor/`).
- Interpretador sequencial de comandos de eventos, diálogos ou sistema de batalha.
- Animação avançada de spritesheets ou áudio.

## Critérios de sucesso
- `runtime/` respeita as fronteiras de importação definidas em `docs/ARCHITECTURE.md` (importa apenas `core/` e `pygame`, nunca `editor/` ou `PySide6`).
- `<PYTHON_VENV> scripts/check_architecture.py`, `<PYTHON_VENV> -m ruff check .` e `set SDL_VIDEODRIVER=dummy && <PYTHON_VENV> -m pytest tests/unit tests/integration` passam sem erros.
