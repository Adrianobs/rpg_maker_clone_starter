"""Paleta de tileset vertical baseada em PNG com rolagem e fallback seguro."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QScrollArea, QWidget

from core.tileset import (
    TilesetSpec,
    get_tile_rect,
    validate_tileset_dimensions,
)

ROOT_DIR = Path(__file__).resolve().parent.parent


class QtTilesetCache:
    """Carrega um PNG de tileset em ``QPixmap`` e mantém cache de recortes."""

    def __init__(self, tile_size: int = 32) -> None:
        self.tile_size = tile_size
        self.spec: TilesetSpec | None = None
        self.pixmap: QPixmap | None = None
        self.is_fallback: bool = True
        self._tile_cache: dict[int, QPixmap] = {}

    def load(self, path: Path | str | None, tile_size: int | None = None) -> bool:
        """Carrega o PNG indicado. Retorna ``True`` se válido, ``False`` em fallback."""
        if tile_size is not None:
            self.tile_size = tile_size
        self._tile_cache.clear()
        self.spec = None
        self.pixmap = None
        self.is_fallback = True

        if path is None:
            return False
        file_path = Path(path)
        if not file_path.is_file() and not file_path.is_absolute():
            repo_candidate = ROOT_DIR / file_path
            if repo_candidate.is_file():
                file_path = repo_candidate
        if not file_path.is_file():
            return False

        pixmap = QPixmap(str(file_path))
        if pixmap.isNull():
            return False

        try:
            spec = validate_tileset_dimensions(
                pixmap.width(),
                pixmap.height(),
                self.tile_size,
            )
        except ValueError:
            return False

        self.pixmap = pixmap
        self.spec = spec
        self.is_fallback = False
        return True

    def get_tile_pixmap(self, tile_id: int) -> QPixmap | None:
        """Retorna o recorte ``QPixmap`` do ``tile_id`` ou ``None`` em fallback/inválido."""
        if self.pixmap is None or self.spec is None or tile_id < 0:
            return None
        if tile_id >= self.spec.total_tiles:
            return None
        cached = self._tile_cache.get(tile_id)
        if cached is not None:
            return cached
        rect = get_tile_rect(tile_id, self.spec)
        sliced = self.pixmap.copy(rect.x, rect.y, rect.width, rect.height)
        self._tile_cache[tile_id] = sliced
        return sliced


class _TilesetGridWidget(QWidget):
    """Widget interno que desenha a grade vertical de recortes do tileset."""

    tile_selected = Signal(int)

    def __init__(
        self,
        cache: QtTilesetCache,
        fallback_tile_count: int = 16,
        fallback_cols: int = 8,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.cache = cache
        self.fallback_tile_count = fallback_tile_count
        self.fallback_cols = fallback_cols
        self.selected_tile_id = 0
        self._update_size()

    @property
    def cols(self) -> int:
        if self.cache.spec is not None:
            return self.cache.spec.cols
        return self.fallback_cols

    @property
    def total_tiles(self) -> int:
        if self.cache.spec is not None:
            return self.cache.spec.total_tiles
        return self.fallback_tile_count

    @property
    def rows(self) -> int:
        c = max(1, self.cols)
        return (self.total_tiles + c - 1) // c

    def _update_size(self) -> None:
        ts = self.cache.tile_size
        self.setFixedSize(self.cols * ts, max(1, self.rows) * ts)

    def tile_id_at(self, x: float, y: float) -> int | None:
        ts = self.cache.tile_size
        if ts <= 0:
            return None
        col = int(x // ts)
        row = int(y // ts)
        if col < 0 or col >= self.cols or row < 0 or row >= self.rows:
            return None
        tile_id = row * self.cols + col
        if 0 <= tile_id < self.total_tiles:
            return tile_id
        return None

    def select_tile(self, tile_id: int) -> None:
        if 0 <= tile_id < self.total_tiles:
            self.selected_tile_id = tile_id
            self.tile_selected.emit(tile_id)
            self.update()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            return
        pos = event.position()
        tile_id = self.tile_id_at(pos.x(), pos.y())
        if tile_id is not None:
            self.select_tile(tile_id)

    def paintEvent(self, _event: object) -> None:
        painter = QPainter(self)
        ts = self.cache.tile_size
        painter.fillRect(self.rect(), QColor(30, 34, 40))

        cols = self.cols
        for tile_id in range(self.total_tiles):
            col = tile_id % cols
            row = tile_id // cols
            px = col * ts
            py = row * ts
            tile_pm = self.cache.get_tile_pixmap(tile_id)
            if tile_pm is not None:
                painter.drawPixmap(px, py, tile_pm)
            else:
                color = QColor.fromHsv((tile_id * 47) % 360, 140, 210)
                painter.fillRect(px, py, ts, ts, color)
                painter.setPen(QColor(20, 20, 20))
                painter.drawText(px + 4, py + ts - 8, str(tile_id))

        # Grade sutil
        painter.setPen(QPen(QColor(65, 72, 82), 1))
        for c in range(cols + 1):
            painter.drawLine(c * ts, 0, c * ts, self.rows * ts)
        for r in range(self.rows + 1):
            painter.drawLine(0, r * ts, cols * ts, r * ts)

        # Destaque do tile selecionado
        sel_col = self.selected_tile_id % cols
        sel_row = self.selected_tile_id // cols
        painter.setPen(QPen(QColor(255, 220, 60), 2))
        painter.drawRect(sel_col * ts + 1, sel_row * ts + 1, ts - 2, ts - 2)


class TilesetPalette(QScrollArea):
    """Área rolável vertical exibindo os tiles reais de um tileset PNG."""

    tile_selected = Signal(int)

    def __init__(
        self,
        tile_size: int = 32,
        tileset_path: Path | str | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWidgetResizable(False)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)

        self.cache = QtTilesetCache(tile_size=tile_size)
        self.grid = _TilesetGridWidget(self.cache, parent=self)
        self.grid.tile_selected.connect(self.tile_selected.emit)
        self.setWidget(self.grid)

        if tileset_path is not None:
            self.load_tileset(tileset_path, tile_size=tile_size)

    @property
    def is_fallback(self) -> bool:
        """Indica se a paleta está operando em modo fallback seguro."""
        return self.cache.is_fallback

    @property
    def selected_tile_id(self) -> int:
        """Retorna o ID do tile atualmente selecionado."""
        return self.grid.selected_tile_id

    def load_tileset(self, path: Path | str | None, tile_size: int | None = None) -> bool:
        """Carrega (ou recarrega) o PNG na paleta com fallback seguro."""
        loaded = self.cache.load(path, tile_size=tile_size)
        self.grid._update_size()
        if self.grid.selected_tile_id >= self.grid.total_tiles:
            self.grid.selected_tile_id = 0
            self.tile_selected.emit(0)
        self.grid.update()
        return loaded

    def select_tile(self, tile_id: int) -> None:
        """Seleciona programaticamente um tile válido."""
        self.grid.select_tile(tile_id)
