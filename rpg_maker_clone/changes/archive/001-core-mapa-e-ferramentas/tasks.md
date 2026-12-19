# Tarefas: 001-core-mapa-e-ferramentas

Execute UMA tarefa por sessão em chat limpo. Em todas as tarefas, garanta primeiro o ambiente virtual pronto com `requirements.txt` instalado conforme `AGENTS.md`.

1. **Tarefa 1:** criar `core/__init__.py`, `core/map_data.py` e `tests/unit/test_map_data.py` cobrindo criação, gravação, leitura e validação contra `schemas/map.schema.json`.
   Comando: `<PYTHON_VENV> -m pytest tests/unit/test_map_data.py`
2. **Tarefa 2:** criar `core/variables.py` e `tests/unit/test_variables.py` cobrindo os 5 tipos, erros de tipo e persistência UTF-8 contra `schemas/variables.schema.json`.
   Comando: `<PYTHON_VENV> -m pytest tests/unit/test_variables.py`
3. **Tarefa 3:** criar `core/drawing_tools.py` e `tests/unit/test_drawing_tools.py` cobrindo lápis, borracha, balde, retângulo, círculo, triângulo por 3 vértices, polígono livre e pilha de desfazer/refazer.
   Comando: `<PYTHON_VENV> -m pytest tests/unit/test_drawing_tools.py`
4. **Tarefa 4:** rodar `<PYTHON_VENV> scripts/check_architecture.py`, `<PYTHON_VENV> -m ruff check .` e chamar o agente auditor no `git diff`.
