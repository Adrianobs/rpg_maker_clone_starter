"""Componente reutilizável de seção colapsável para uso dentro de QSplitter."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QSizePolicy, QToolButton, QVBoxLayout, QWidget


class CollapsibleSection(QWidget):
    """Seção com cabeçalho clicável que minimiza/expande seu widget de conteúdo."""

    toggled = Signal(bool)

    def __init__(
        self,
        title: str,
        content: QWidget | None = None,
        collapsed: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._collapsed = False

        self.toggle_button = QToolButton(self)
        self.toggle_button.setText(title)
        self.toggle_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.toggle_button.setArrowType(Qt.ArrowType.DownArrow)
        self.toggle_button.setCheckable(True)
        self.toggle_button.setChecked(True)
        self.toggle_button.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )
        self.toggle_button.clicked.connect(self._on_header_clicked)

        self.content_area = QWidget(self)
        self._content_layout = QVBoxLayout(self.content_area)
        self._content_layout.setContentsMargins(0, 0, 0, 0)
        self._content_layout.setSpacing(0)

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(2)
        root_layout.addWidget(self.toggle_button)
        root_layout.addWidget(self.content_area)

        if content is not None:
            self.set_content(content)

        if collapsed:
            self.set_collapsed(True)

    def set_content(self, widget: QWidget) -> None:
        """Define o widget exibido dentro da área colapsável."""
        while self._content_layout.count():
            item = self._content_layout.takeAt(0)
            if item.widget() is not None:
                item.widget().setParent(None)
        self._content_layout.addWidget(widget)

    def is_collapsed(self) -> bool:
        """Retorna True quando a seção está minimizada."""
        return self._collapsed

    def set_collapsed(self, collapsed: bool) -> None:
        """Minimiza ou expande a seção sem afetar os demais painéis."""
        self._collapsed = bool(collapsed)
        expanded = not self._collapsed
        self.content_area.setVisible(expanded)
        self.toggle_button.setChecked(expanded)
        self.toggle_button.setArrowType(
            Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow
        )
        self.toggled.emit(expanded)

    def toggle(self) -> None:
        """Alterna entre minimizado e expandido."""
        self.set_collapsed(not self._collapsed)

    def _on_header_clicked(self, checked: bool) -> None:
        self.set_collapsed(not checked)
