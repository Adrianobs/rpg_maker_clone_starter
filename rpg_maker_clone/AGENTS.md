# Regras Globais do Projeto

Ambiente alvo: Windows 11, Python 3.12, PySide6, pygame-ce, pytest, pytest-qt, ruff e mypy.

## Comandos obrigatórios
- Verificar arquitetura: `python scripts/check_architecture.py`
- Linter e formatação: `ruff check .`
- Testes completos: `pytest`
- Testes sem janela gráfica: `set SDL_VIDEODRIVER=dummy && pytest tests/unit tests/integration`

## Regras fixas
1. Use `pathlib.Path` em toda manipulação de arquivos e sempre passe `encoding="utf-8"` ao ler ou salvar JSON.
2. A pasta `core/` nunca importa PySide6, pygame ou bibliotecas de interface gráfica.
3. Nunca edite arquivos fora da lista permitida na tarefa atual.
4. Nunca apague ou enfraqueça um `assert` em testes antigos sem justificativa explícita vinda da spec.
5. Nunca invente arquivos ou funções não lidos. Se faltar informação, pare e responda apenas: `PRECISO DE: caminho/do/arquivo + motivo`.
6. Nunca leia pastas pesadas ou geradas: `.venv/`, `__pycache__/`, `.pytest_cache/`, `changes/archive/`, `assets/raw/`.
7. Limite de autocorreção: se um teste falhar 3 vezes seguidas, pare e peça intervenção humana.

## Definição de Pronto
Uma tarefa só termina quando o código, os testes com entrada de dados simulada, o script `check_architecture.py`, o `ruff check .` e a atualização da spec viva passarem sem erros.
