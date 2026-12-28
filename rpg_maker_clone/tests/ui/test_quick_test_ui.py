"""Testes de UI para o modo de teste rápido na EditorMainWindow."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

from PySide6.QtCore import QPoint, Qt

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


def test_quick_test_flushes_pending_event_edits_and_executes_real_runtime(
    qtbot,
    tmp_path: Path,
) -> None:
    """Regressão: Teste Rápido descarrega edições sem perda de foco e roda runtime real headless."""
    window = EditorMainWindow()
    qtbot.addWidget(window)
    window.show()
    ts = window.canvas.tile_size

    window.variable_store.create("energia", "int", 100)
    window.event_mode_action.setChecked(True)
    qtbot.mouseDClick(
        window.canvas,
        Qt.MouseButton.LeftButton,
        pos=QPoint(2 * ts + ts // 2, 1 * ts + ts // 2),
    )
    # Digita no QLineEdit sem pressionar Enter nem perder foco (como clicar em QToolBar)
    window.event_inspector.id_input.setFocus()
    window.event_inspector.id_input.setText("npc_sem_perder_foco")

    fake_proc = MagicMock()
    with patch("editor.main_window.subprocess.Popen", return_value=fake_proc):
        _proc, map_path, variables_path = window.launch_quick_test(output_dir=tmp_path)

    saved_map = json.loads(map_path.read_text(encoding="utf-8"))
    assert saved_map["eventos"][0]["id"] == "npc_sem_perder_foco"

    env = os.environ.copy()
    env["SDL_VIDEODRIVER"] = "dummy"
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "runtime",
            "--map",
            str(map_path),
            "--variables",
            str(variables_path),
            "--max-frames",
            "2",
        ],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
