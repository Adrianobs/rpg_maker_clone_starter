# Proposal 005: Teste Rápido e Watchdogs

## Motivação
Permitir que o usuário valide mapas e eventos diretamente a partir do editor com um clique (modo de teste rápido), ao mesmo tempo em que o motor `runtime/` monitora anomalias críticas de execução por meio de watchdogs.

## Escopo
1. **Watchdogs em `runtime/`**:
   - Detecção de loops infinitos ou excesso de comandos na execução de eventos.
   - Detecção de travamento de renderização (tempo excessivo sem avanço de quadro).
   - Detecção de corrupção de estado das variáveis tipadas (validação contra o esquema/tipos esperados).
2. **Teste rápido em `editor/`**:
   - Ação na barra de ferramentas para salvar o mapa atual (e variáveis) em arquivo JSON UTF-8 e iniciar `runtime/` em subprocesso isolado a partir do mapa aberto.
3. **Testes automatizados em `tests/`**:
   - Testes unitários/integração headless para watchdogs em `tests/unit/` e `tests/integration/`.
   - Testes de interface com `pytest-qt` validando o disparo do teste rápido em `tests/ui/`.

## Fora de Escopo
- Publicação/exportação de build standalone do jogo.
- Depurador visual passo a passo com breakpoints no editor.
