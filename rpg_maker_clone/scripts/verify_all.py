"""Script unificado de verificação com saída concisa para economia de tokens."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent


def find_python_venv() -> str:
    candidates = [
        ROOT_DIR / ".venv" / "Scripts" / "python.exe",
        ROOT_DIR.parent / ".venv" / "Scripts" / "python.exe",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    return sys.executable


def validate_schemas() -> bool:
    schemas_dir = ROOT_DIR / "schemas"
    files = sorted(schemas_dir.glob("*.json"))
    if not files:
        print("FALHA na etapa: schemas (nenhum arquivo .json encontrado)")
        return False

    loaded: dict[str, dict] = {}
    for path in files:
        try:
            loaded[path.name] = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            print(f"FALHA na etapa: schemas/{path.name} ({exc})")
            return False

    try:
        import jsonschema  # type: ignore
    except ImportError:
        return True

    for name, schema in loaded.items():
        try:
            jsonschema.Draft202012Validator.check_schema(schema)
        except jsonschema.SchemaError as exc:
            print(f"FALHA na etapa: schemas/{name} inválido ({exc.message})")
            return False
    return True


def main() -> None:
    python_exe = find_python_venv()
    pytest_env = os.environ.copy()
    pytest_env["SDL_VIDEODRIVER"] = "dummy"

    steps = [
        ("check_architecture", [python_exe, "scripts/check_architecture.py"], None),
        ("ruff check", [python_exe, "-m", "ruff", "check", "."], None),
        ("pytest", [python_exe, "-m", "pytest", "-q"], pytest_env),
    ]

    if not validate_schemas():
        sys.exit(1)

    for name, cmd, env in steps:
        result = subprocess.run(
            cmd,
            cwd=ROOT_DIR,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            print(f"FALHA na etapa: {name}")
            if result.stdout:
                print("--- stdout ---")
                print(result.stdout.strip())
            if result.stderr:
                print("--- stderr ---")
                print(result.stderr.strip())
            sys.exit(1)

    print("VERIFY_ALL: OK")
    sys.exit(0)


if __name__ == "__main__":
    main()
