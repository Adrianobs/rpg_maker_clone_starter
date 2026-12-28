"""Ponto de entrada executável do editor desktop (`python -m editor`)."""

from __future__ import annotations

import sys
from collections.abc import Sequence

from PySide6.QtWidgets import QApplication

from editor.main_window import EditorMainWindow


def main(argv: Sequence[str] | None = None) -> int:
    """Inicia a aplicação desktop PySide6 do editor."""
    args = list(sys.argv if argv is None else argv)
    app = QApplication(args)
    window = EditorMainWindow()
    window.show()
    return int(app.exec())


if __name__ == "__main__":
    raise SystemExit(main())
