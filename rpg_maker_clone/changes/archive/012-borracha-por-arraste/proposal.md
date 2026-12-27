# Proposal: 012-borracha-por-arraste

## Contexto e Problema
Atualmente, a ferramenta **borracha** no canvas do editor apaga tiles apenas por clique individual (ou sem agrupar um traço contínuo de arraste no histórico). Além disso, não há uma forma rápida de limpar áreas retangulares grandes sem apagar célula por célula.

O pincel (`lapis`/`pincel`) já oferece pintura contínua por arraste com agrupamento em uma única operação de undo/redo, e as ferramentas geométricas (`retangulo`, `circulo`, etc.) já oferecem pré-visualização dinâmica durante o arraste.

## Objetivo
Evoluir a ferramenta **borracha** em `editor/` para suportar:
1. **Borracha contínua por arraste:** pressionar o botão esquerdo do mouse e arrastar sobre o canvas para apagar tiles continuamente, ignorando células repetidas, respeitando camada travada (`_layer_is_locked()`) e agrupando todo o traço em uma única operação no histórico de undo/redo.
2. **Apagar em retângulo com Shift:** ao segurar `Shift` enquanto usa a borracha, permitir arrastar para selecionar uma área retangular (com preview/contorno dinâmico durante o arraste) e apagar todos os tiles da camada ativa dentro desse retângulo ao soltar o botão esquerdo, também como uma única operação no histórico de undo/redo.
3. **Limpeza de estado:** garantir que o estado de arraste e preview da borracha seja limpo ao trocar de ferramenta, camada ou entrar em modo de eventos/colisão.
4. **Cobertura de testes automatizados (`pytest-qt`):** validar arraste contínuo + undo/redo único, borracha em camada travada, e `Shift` + arraste com preview retangular + apagar região + undo/redo único.

## Escopo
- **Inclui:** comportamento da ferramenta borracha no canvas do editor (`editor/`), especificações delta em `editor_interface` e `ferramentas_desenho`, e testes de UI em `tests/ui/`.
- **Não inclui:** alterações em `runtime/`, `schemas/` ou mudança no formato JSON dos mapas. A lógica de `core/` é reutilizada se já cobrir operações em lote; nenhuma mudança fora do escopo de borracha por arraste.

## Capacidades Afetadas
- `editor_interface` (`MODIFIED`)
- `ferramentas_desenho` (`MODIFIED`)
