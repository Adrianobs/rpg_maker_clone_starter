# Design 004: Eventos e Variáveis

## Arquitetura
Respeitando `docs/ARCHITECTURE.md`:
- `core/`: permanece sem interface gráfica (`core/variables.py` e modelos de dados puros).
- `editor/`: importa apenas `core/` e `PySide6`.
- `runtime/`: importa apenas `core/` e `pygame`.

### Módulos previstos
1. `editor/variables_dialog.py` (`VariablesDialog`):
   - Gerenciador global de variáveis tipadas (`booleano`, `inteiro`, `decimal`, `texto`, `lista`, `dicionario`) integrado a `core/variables.py`.
   - Permite criar, nomear, tipar, editar valor inicial e filtrar por tipo ou nome.
2. `editor/event_inspector.py` (`EventInspector` e `EventPageEditor`):
   - Propriedades do evento: ID, nome, sprite, posição inicial `(x, y)`, direção inicial, flag de bloqueio e rota de movimento manual.
   - Gerenciador de páginas condicionais (lista de condições por variável/operador/valor).
   - Construtor visual de comandos no-code em JSON (ex.: `definir_variavel`, `mostrar_mensagem`, `mover_entidade`, `condicional`).
3. `editor/map_canvas.py` (extensão):
   - Alternância entre modo de tiles e modo de eventos sobreposto às camadas do mapa.
   - Seleção, criação e reposicionamento de eventos por clique na célula.
4. `runtime/events.py` (`EventInterpreter`):
   - Avaliação de condições das páginas do evento sobre o estado das variáveis.
   - Execução sequencial dos comandos JSON da página ativa (`definir_variavel`, `mostrar_mensagem`, `mover_entidade`, `condicional`).
5. Testes automatizados:
   - `tests/unit/test_event_commands.py`
   - `tests/integration/test_event_interpreter.py`
   - `tests/ui/test_events_and_variables_ui.py`
