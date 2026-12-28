# Proposta: 017-paleta-colisao-direcional

## Motivação
Atualmente a camada de colisão do projeto (`colisao` em `schemas/map.schema.json`) aceita apenas dois valores binários: `0` (passável) e `1` (bloqueado). No editor, o modo **Editar Colisão** não oferece uma paleta dedicada para escolher diferentes tipos de passagem ou bloqueio direcional, o que limita a criação de cenários clássicos de RPG (como beiradas, pontes, rampas, passagens unidirecionais e bloqueios por direção).

## Objetivo
Evoluir o modelo de colisão do mapa, a interface do editor e a leitura de colisão do runtime para suportar **colisão direcional por bitmask** e **níveis de bloqueio (`LVL 0`, `LVL 1`, `LVL BLK`)**, mantendo total compatibilidade retroativa com mapas antigos (`0` e `1`).

## Escopo
1. **Core e Schema (`schemas/map.schema.json`, `core/`):**
   - Atualizar o schema da matriz `colisao` para aceitar inteiros com bitmask direcional e níveis de camada/bloqueio, preservando `0` (livre) e `1` (bloqueio total legado).
   - Adicionar constantes e helpers puros de codificação/decodificação de colisão direcional em `core/collision.py` (ou reutilizados por `core/map_data.py`, `editor/` e `runtime/`).
   - Garantir que `resize_map` e validações de mapa preservem todos os códigos direcionais.
2. **Editor (`editor/`):**
   - Ao ativar o modo **Editar Colisão**, substituir os tiles da paleta na barra lateral esquerda por ícones/tiles gerados programaticamente (`QPainter`/`QPixmap`, sem PNGs externos) representando:
     - Livre (`0`)
     - Bloqueio total (`1` / `LVL BLK`)
     - Todas as combinações direcionais (`cima`, `baixo`, `esquerda`, `direita` — unidirecional e bidirecional)
     - Níveis `LVL 0`, `LVL 1` e `LVL BLK`
   - Ao desativar o modo **Editar Colisão**, restaurar automaticamente a paleta de tileset do mapa ativo.
   - Atualizar o overlay de colisão no `MapCanvas` para desenhar visualmente as setas/bloqueios direcionais sobre as células editadas.
3. **Runtime (`runtime/`):**
   - Atualizar `runtime/collision.py` para respeitar as restrições direcionais ao entrar ou sair de células, mantendo compatibilidade com `1` (bloqueio total) e `0` (livre).
4. **Testes (`tests/`):**
   - Unitários (`tests/unit/`): validação de schema, helpers de bitmask, redimensionamento e compatibilidade retroativa com `0`/`1`.
   - Integração (`tests/integration/`): simulação headless de movimento bloqueando direção proibida e permitindo direção liberada.
   - UI (`tests/ui/`): `pytest-qt` em `EditorMainWindow()` validando troca de paleta ao ativar/desativar **Editar Colisão**, pintura de tile direcional no canvas e restauração da paleta de tileset.

## Fora de escopo
- Padronização de tiles para 64×64 (item `018` do backlog).
- Folha de autotile infinita na vertical (item `018` do backlog).
- Dependência de imagens PNG externas para os ícones da paleta de colisão.
