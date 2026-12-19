"""Testes de UI para o modo de teste rápido na EditorMainWindow."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

from editor.main_window import EditorMainWindow


def test_quick_test_action_saves_json_and_launches_subprocess(qtbot, tmp_path: Path) -> None:
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.variable_store.create("moedas", "int", 42)

    assert window.quick_test_action.text() == "Teste Rápido"

    fake_proc = MagicMock()
    with patch("editor.main_window.subprocess.Popen", return_value=fake_proc) as popen_mock:
        proc, map_path, variables_path = window.launch_quick_test(output_dir=tmp_path)

    assert proc is fake_proc
    assert map_path.exists()
    assert variables_path.exists()

    saved_map = json.loads(map_path.read_text(encoding="utf-8"))
    saved_vars = json.loads(variables_path.read_text(encoding="utf-8"))
    assert saved_map == window.canvas.map_data
    assert saved_vars["moedas"]["valor"] == 42

    popen_mock.assert_called_once_with(
        [
            sys.executable,
            "-m",
            "runtime",
            "--map",
            str(map_path),
            "--variables",
            str(variables_path),
        ]
    )
