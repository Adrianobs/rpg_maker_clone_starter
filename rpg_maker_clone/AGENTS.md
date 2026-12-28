# Regras Globais do Projeto

Ambiente alvo: Windows 11, Python 3.12, PySide6, pygame-ce, pytest, pytest-qt e ruff.

## Preparação automática do ambiente
Antes de executar testes, linter ou checagem de arquitetura:
1. Localize o executável Python do ambiente virtual verificando `.venv\Scripts\python.exe` e `..\.venv\Scripts\python.exe`. Se nenhum existir, crie `.venv` com `python -m venv .venv` e use `.venv\Scripts\python.exe`.
2. Verifique se `pytest`, `ruff` e `jsonschema` podem ser importados pelo Python do `.venv`. Se qualquer um faltar, execute imediatamente `<PYTHON_VENV> -m pip install -r requirements.txt`.
3. Use sempre `<PYTHON_VENV> -m pytest` e `<PYTHON_VENV> -m ruff` em vez de chamar `pytest` ou `ruff` direto no PATH global.

## Comandos obrigatórios
- Validação completa (use sempre ao final de cada tarefa): `<PYTHON_VENV> scripts/verify_all.py`
- Verificar arquitetura: `<PYTHON_VENV> scripts/check_architecture.py`
- Linter e formatação: `<PYTHON_VENV> -m ruff check .`
- Testes completos: `<PYTHON_VENV> -m pytest`
- Testes sem janela gráfica: `set SDL_VIDEODRIVER=dummy && <PYTHON_VENV> -m pytest tests/unit tests/integration`

## Regras fixas
1. Use `pathlib.Path` em toda manipulação de arquivos e sempre passe `encoding="utf-8"` ao ler ou salvar JSON.
2. A pasta `core/` nunca importa PySide6, pygame ou bibliotecas de interface gráfica.
3. Nunca edite arquivos fora da lista permitida na tarefa atual.
4. Nunca apague ou enfraqueça um `assert` em testes antigos sem justificativa explícita vinda da spec.
5. Nunca invente arquivos ou funções não lidos. Se faltar informação, pare e responda apenas: `PRECISO DE: caminho/do/arquivo + motivo`.
6. Nunca leia pastas pesadas ou geradas: `.venv/`, `__pycache__/`, `.pytest_cache/`, `changes/archive/`, `assets/raw/`.
7. Limite de autocorreção: se um teste falhar 3 vezes seguidas, pare e peça intervenção humana.

## Regras de Qualidade de Teste
1. É proibido mockar o próprio alvo da tarefa (ex.: não mockar `subprocess.Popen` quando a tarefa testa que o `runtime` inicia).
2. Testes de UI (`tests/ui/`) devem instanciar a janela real (`EditorMainWindow()`) e simular interações de usuário via `pytest-qt` (`qtbot.mouseClick`, `mousePress`, `mouseMove`, `mouseRelease`, `keyClick`), em vez de chamar métodos privados (`_...`) ou atalhos internos.
3. Testes que alteram `map_data`, redimensionamento ou camadas devem validar que `canvas`, `minimap`, `layer_panel` e `event_inspector` permanecem sincronizados na mesma referência/estado.
4. **Revisão Periódica:** a cada 3–5 mudanças concluídas por agentes leves, abrir uma sessão de revisão/QA com modelo mais forte focada em estado dessincronizado e testes E2E reais.

## Definição de Pronto
Uma tarefa só termina quando o ambiente virtual estiver com `requirements.txt` instalado, o código e os testes com entrada de dados simulada forem criados, e `check_architecture.py`, `ruff check .` e `pytest` passarem sem erros.
