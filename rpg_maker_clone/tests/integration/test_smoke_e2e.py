"""Teste de fumaça E2E headless: EditorMainWindow padrão -> schema -> runtime real."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import jsonschema

from core.map_data import save_map
from editor.main_window import EditorMainWindow

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
MAP_SCHEMA_PATH = ROOT_DIR / "schemas" / "map.schema.json"


def test_default_editor_map_valid_and_runs_in_runtime(qtbot, tmp_path: Path) -> None:
    """Instancia EditorMainWindow padrão, valida schema e executa 5 frames no runtime real."""
    window = EditorMainWindow()
    qtbot.addWidget(window)

    map_data = window.canvas.map_data
    schema = json.loads(MAP_SCHEMA_PATH.read_text(encoding="utf-8"))
    jsonschema.validate(instance=map_data, schema=schema)

    map_file = tmp_path / "smoke_map.json"
    save_map(map_data, map_file)

    env = os.environ.copy()
    env["SDL_VIDEODRIVER"] = "dummy"

    result = subprocess.run(
        [sys.executable, "-m", "runtime", "--map", str(map_file), "--max-frames", "5"],
        cwd=ROOT_DIR,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )

    assert result.returncode == 0, (
        f"Runtime falhou (rc={result.returncode}).\n"
        f"stdout:\n{result.stdout}\n"
        f"stderr:\n{result.stderr}"
    )
