# Design 002: Runtime de Navegação e Colisão

## Fronteiras e arquitetura
Conforme `docs/ARCHITECTURE.md`:
- `runtime/` pode importar `core/` e `pygame`. Não pode importar `editor/` nem `PySide6`.
- `core/` permanece livre de dependências gráficas.

## Módulos propostos em `runtime/`
1. `runtime/loop.py`
   - Define o loop principal com passo fixo (ex.: `FIXED_DT = 1.0 / 60.0`) e limite máximo de `dt` (`max_frame_dt`) para evitar espiral da morte em quedas de quadro.
   - Separa `update(dt)` (lógica determinística) de `render(surface)` (desenho), permitindo execução headless nos testes.
2. `runtime/movement.py`
   - Representa a posição do jogador e caixa delimitadora (`AABB`) em ponto flutuante (`float`).
   - Calcula o vetor de direção a partir das teclas/entradas virtuais em 8 direções (`dx, dy ∈ {-1, 0, 1}`).
   - Normaliza o vetor quando `dx != 0` e `dy != 0` dividindo por `math.hypot(dx, dy)` (ou `sqrt(2)`), garantindo que a velocidade diagonal seja igual à ortogonal.
3. `runtime/collision.py`
   - Verifica interseção `AABB` contra tiles sólidos e eventos bloqueantes.
   - Resolve colisão contínua separando o deslocamento nos eixos X e Y (ou via varredura por subpassos), impedindo tunelamento e permitindo deslizar ao longo de paredes.
4. `runtime/renderer.py`
   - Renderiza as 5 camadas do mapa em ordem vertical:
     1. Camadas classificadas como `abaixo_jogador` (0, 1, 2).
     2. Entidade do jogador (e eventos no nível do jogador, se aplicável).
     3. Camadas classificadas como `acima_jogador` (3, 4).
   - Suporta `pygame.Surface` criada em modo headless (`SDL_VIDEODRIVER=dummy`).

## Estratégia de testes em `tests/integration/`
- `tests/integration/test_runtime_navigation.py`:
  - Inicializa o ambiente headless com `SDL_VIDEODRIVER=dummy`.
  - Injeta entrada de teclado virtual (ou estado de teclas simulado) no loop/atualizador de passo fixo.
  - Valida que o deslocamento diagonal normalizado tem a mesma magnitude euclidiana que o deslocamento ortogonal no mesmo intervalo de tempo.
  - Valida que o jogador é bloqueado por tiles sólidos e por eventos bloqueantes sem atravessar suas caixas delimitadoras.
  - Valida a ordem de renderização das 5 camadas (`abaixo_jogador` antes do jogador, `acima_jogador` depois do jogador).
