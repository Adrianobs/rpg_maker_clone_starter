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


def main() -> None:
    python_exe = find_python_venv()
    pytest_env = os.environ.copy()
    pytest_env["SDL_VIDEODRIVER"] = "dummy"

    steps = [
        (
            "check_architecture",
            [python_exe, "scripts/check_architecture.py"],
            None,
        ),
        (
            "ruff check",
            [python_exe, "-m", "ruff", "check", "."],
            None,
        ),
        (
            "pytest",
            [python_exe, "-m", "pytest"],
            pytest_env,
        ),
    ]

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
