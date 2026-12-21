"""Verificação rígida das fronteiras de importação entre camadas."""

from __future__ import annotations

import ast
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]

REGRAS = {
    "core": {"PySide6", "pygame", "editor", "runtime"},
    "runtime": {"PySide6", "editor"},
    "editor": {"runtime"},
}


def _resolver_modulo_relativo(caminho: Path, no: ast.ImportFrom) -> str:
    partes = list(caminho.relative_to(ROOT_DIR).parent.parts)
    if no.level > 1:
        corte = no.level - 1
        partes = partes[:-corte] if corte <= len(partes) else []
    if no.module:
        partes.extend(no.module.split("."))
    return partes[0] if partes else ""


def verificar_arquivo(caminho: Path, camada: str) -> list[str]:
    proibidos = REGRAS[camada]
    arvore = ast.parse(caminho.read_text(encoding="utf-8"), filename=str(caminho))
    rel = caminho.relative_to(ROOT_DIR)
    erros: list[str] = []
    for no in ast.walk(arvore):
        if isinstance(no, ast.Import):
            for alias in no.names:
                raiz = alias.name.split(".")[0]
                if raiz in proibidos:
                    erros.append(f"{rel}:{no.lineno} importa módulo proibido {raiz}")
        elif isinstance(no, ast.ImportFrom):
            raiz = (
                _resolver_modulo_relativo(caminho, no)
                if no.level > 0
                else (no.module.split(".")[0] if no.module else "")
            )
            if raiz in proibidos:
                erros.append(f"{rel}:{no.lineno} importa módulo proibido {raiz}")
    return erros


def main() -> int:
    falhas: list[str] = []
    for camada in REGRAS:
        pasta = ROOT_DIR / camada
        if not pasta.exists():
            falhas.append(f"Diretório obrigatório ausente: {camada}/")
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
