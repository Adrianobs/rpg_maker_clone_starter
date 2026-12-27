# Proposal: 010-camada-de-colisao-e-profundidade

## Objetivo
Adicionar uma camada/matriz dedicada de colisão (`colisao`) ao contrato de dados do mapa, com edição visual por overlay semitransparente no `editor/` (ferramentas `lápis`, `borracha` e `retângulo` sem alterar tiles) e leitura direta no `runtime/collision.py` (mantendo o overlay invisível no jogo). Adicionalmente, definir o padrão de profundidade das 5 camadas em novos mapas como: 2 camadas `abaixo_jogador`, 1 camada na mesma altura do jogador (`mesma_altura` / Y-sort) e 2 camadas `acima_jogador`.

## Motivação
Atualmente a colisão do mapa não possui uma matriz independente persistida em `schemas/map.schema.json`, e as camadas usam apenas `abaixo_jogador` e `acima_jogador`. Separar colisão da camada visual simplifica a criação de cenários no-code (ex.: paredes decorativas, pontes, tetos) e prepara a base para ordenação por profundidade (Y-sort) entre jogador e eventos.

## Escopo
- **Incluído:**
  - Propriedade opcional `colisao` em `schemas/map.schema.json` (mantendo compatibilidade retroativa com mapas antigos sem `colisao`) e novo valor `mesma_altura` no enum `posicao_vertical`.
  - Criação, validação e redimensionamento de `colisao` em `core/map_data.py` e profundidade padrão `2 abaixo_jogador + 1 mesma_altura + 2 acima_jogador`.
  - Modo **Editar Colisão** no `editor/` com overlay vermelho semitransparente sobre células bloqueadas e suporte a `lápis`, `borracha` e `retângulo` sem alterar as 5 camadas visuais.
  - Leitura da matriz `colisao` em `runtime/collision.py` e ordenação de renderização contemplando `mesma_altura` no `runtime/` (overlay invisível durante o jogo).
  - Testes unitários (`tests/unit/`), de integração (`tests/integration/`) e de UI (`tests/ui/` com `pytest-qt`).
- **Excluído:**
  - Alteração de formatos de tileset PNG ou de comandos de eventos.
  - Colisão por pixel/sub-tile (permanece baseada em células da grade).

## Riscos e Mitigação
- **Compatibilidade retroativa:** Mapas antigos sem o campo `colisao` ou usando apenas `abaixo_jogador`/`acima_jogador` continuarão válidos perante o schema e serão tratados com matriz de colisão vazia (`0` / passável) quando `colisao` estiver ausente.
