import ast
import sys
from pathlib import Path

REGRAS = {
    "core": {"PySide6", "pygame", "editor", "runtime"},
    "runtime": {"PySide6", "editor"},
}


def verificar_arquivo(caminho: Path, camada: str) -> list[str]:
    proibidos = REGRAS[camada]
    arvore = ast.parse(caminho.read_text(encoding="utf-8"))
    erros = []
    for no in ast.walk(arvore):
        if isinstance(no, ast.Import):
            for alias in no.names:
                raiz = alias.name.split(".")[0]
                if raiz in proibidos:
                    erros.append(f"{caminho}:{no.lineno} importa módulo proibido {raiz}")
        elif isinstance(no, ast.ImportFrom) and no.module:
            raiz = no.module.split(".")[0]
            if raiz in proibidos:
                erros.append(f"{caminho}:{no.lineno} importa módulo proibido {raiz}")
    return erros


def main() -> int:
    falhas = []
    for camada in REGRAS:
        pasta = Path(camada)
        if not pasta.exists():
            continue
        for arquivo in pasta.rglob("*.py"):
            falhas.extend(verificar_arquivo(arquivo, camada))
    if falhas:
        print("\n".join(falhas))
        return 1
    print("Arquitetura válida.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
