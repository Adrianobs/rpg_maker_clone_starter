"""Paleta de tileset vertical baseada em PNG com rolagem e fallback seguro."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QScrollArea, QWidget

from core.autotile import (
    AUTOTILE_BLOCK_ROWS,
    AUTOTILE_COLS,
    get_autotile_cell_coords,
    get_autotile_mask,
    get_terrain_index,
    is_autotile_id,
    make_autotile_id,
)
from core.tileset import (
    TilesetSpec,
    get_tile_rect,
    validate_tileset_dimensions,
)

ROOT_DIR = Path(__file__).resolve().parent.parent


class QtAutotileCache:
    """Carrega uma folha de autotile infinita na vertical (4 colunas, blocos de 4 linhas)."""

    def __init__(self, tile_size: int = 64) -> None:
        self.tile_size = tile_size
        self.pixmap: QPixmap | None = None
        self.terrain_count: int = 0
        self.is_fallback: bool = True
        self._tile_cache: dict[tuple[int, int], QPixmap] = {}

    def load(self, path: Path | str | None, tile_size: int | None = None) -> bool:
        """Carrega o PNG da folha de autotile. Retorna ``True`` se válido."""
        if tile_size is not None:
            self.tile_size = tile_size
        self._tile_cache.clear()
        self.pixmap = None
        self.terrain_count = 0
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

        expected_width = AUTOTILE_COLS * self.tile_size
        block_height = AUTOTILE_BLOCK_ROWS * self.tile_size
        if (
            self.tile_size <= 0
            or pixmap.width() != expected_width
            or pixmap.height() < block_height
            or pixmap.height() % block_height != 0
        ):
            return False

        self.pixmap = pixmap
        self.terrain_count = pixmap.height() // block_height
        self.is_fallback = False
        return True

    def get_autotile_pixmap(self, tile_id: int) -> QPixmap | None:
        """Retorna o recorte ``QPixmap`` RGBA para um ``tile_id >= AUTOTILE_ID_BASE``."""
        if self.pixmap is None or not is_autotile_id(tile_id):
            return None
        terrain_index = get_terrain_index(tile_id)
        mask = get_autotile_mask(tile_id)
        if terrain_index is None or mask is None:
            return None
        if terrain_index < 0 or terrain_index >= self.terrain_count:
            return None

        key = (terrain_index, mask)
        cached = self._tile_cache.get(key)
        if cached is not None:
            return cached

        col, row = get_autotile_cell_coords(terrain_index, mask)
        ts = self.tile_size
        sliced = self.pixmap.copy(col * ts, row * ts, ts, ts)
        self._tile_cache[key] = sliced
        return sliced


class QtTilesetCache:
    """Carrega um PNG de tileset em ``QPixmap`` e mantém cache de recortes."""

    def __init__(self, tile_size: int = 64) -> None:
        self.tile_size = tile_size
        self.spec: TilesetSpec | None = None
        self.pixmap: QPixmap | None = None
        self.is_fallback: bool = True
        self._tile_cache: dict[int, QPixmap] = {}
        self.autotile_cache = QtAutotileCache(tile_size=tile_size)

    def load_autotile(self, path: Path | str | None, tile_size: int | None = None) -> bool:
        """Carrega (ou recarrega) a folha de autotile vertical associada ao cache."""
        return self.autotile_cache.load(path, tile_size=tile_size or self.tile_size)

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
        if is_autotile_id(tile_id):
            return self.autotile_cache.get_autotile_pixmap(tile_id)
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
        tile_size: int = 64,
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


class _AutotileGridWidget(QWidget):
    """Widget interno que desenha a folha de autotile infinita na vertical."""

    tile_selected = Signal(int)

    def __init__(
        self,
        cache: QtAutotileCache,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.cache = cache
        self.selected_tile_id = make_autotile_id(0, 0)
        self._update_size()

    @property
    def terrain_count(self) -> int:
        return self.cache.terrain_count

    @property
    def rows(self) -> int:
        return max(AUTOTILE_BLOCK_ROWS, self.terrain_count * AUTOTILE_BLOCK_ROWS)

    def _update_size(self) -> None:
        ts = self.cache.tile_size
        self.setFixedSize(AUTOTILE_COLS * ts, self.rows * ts)

    def tile_id_at(self, x: float, y: float) -> int | None:
        ts = self.cache.tile_size
        if ts <= 0 or self.terrain_count <= 0:
            return None
        col = int(x // ts)
        row = int(y // ts)
        if col < 0 or col >= AUTOTILE_COLS or row < 0:
            return None
        terrain_index = row // AUTOTILE_BLOCK_ROWS
        if terrain_index >= self.terrain_count:
            return None
        local_row = row % AUTOTILE_BLOCK_ROWS
        mask = local_row * AUTOTILE_COLS + col
        return make_autotile_id(terrain_index, mask)

    def select_tile(self, tile_id: int) -> None:
        if not is_autotile_id(tile_id):
            return
        terrain_index = get_terrain_index(tile_id)
        if terrain_index is None or terrain_index < 0 or terrain_index >= self.terrain_count:
            return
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

        for terrain_index in range(self.terrain_count):
            for mask in range(16):
                tid = make_autotile_id(terrain_index, mask)
                col, row = get_autotile_cell_coords(terrain_index, mask)
                px = col * ts
                py = row * ts
                pm = self.cache.get_autotile_pixmap(tid)
                if pm is not None:
                    painter.drawPixmap(px, py, pm)

        painter.setPen(QPen(QColor(65, 72, 82), 1))
        for c in range(AUTOTILE_COLS + 1):
            painter.drawLine(c * ts, 0, c * ts, self.rows * ts)
        for r in range(self.rows + 1):
            painter.drawLine(0, r * ts, AUTOTILE_COLS * ts, r * ts)

        sel_terrain = get_terrain_index(self.selected_tile_id)
        sel_mask = get_autotile_mask(self.selected_tile_id)
        if (
            sel_terrain is not None
            and sel_mask is not None
            and 0 <= sel_terrain < self.terrain_count
        ):
            sel_col, sel_row = get_autotile_cell_coords(sel_terrain, sel_mask)
            painter.setPen(QPen(QColor(255, 220, 60), 2))
            painter.drawRect(sel_col * ts + 1, sel_row * ts + 1, ts - 2, ts - 2)


class AutotilePalette(QScrollArea):
    """Área rolável vertical exibindo blocos de autotile em 64×64 com transparência RGBA."""

    tile_selected = Signal(int)

    def __init__(
        self,
        tile_size: int = 64,
        autotile_path: Path | str | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWidgetResizable(False)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)

        self.cache = QtAutotileCache(tile_size=tile_size)
        self.grid = _AutotileGridWidget(self.cache, parent=self)
        self.grid.tile_selected.connect(self.tile_selected.emit)
        self.setWidget(self.grid)

        if autotile_path is not None:
            self.load_autotile(autotile_path, tile_size=tile_size)

    @property
    def is_fallback(self) -> bool:
        """Indica se a paleta de autotile está em modo fallback seguro."""
        return self.cache.is_fallback

    @property
    def selected_tile_id(self) -> int:
        """Retorna o ID do autotile atualmente selecionado."""
        return self.grid.selected_tile_id

    def load_autotile(self, path: Path | str | None, tile_size: int | None = None) -> bool:
        """Carrega (ou recarrega) a folha de autotile vertical."""
        loaded = self.cache.load(path, tile_size=tile_size)
        self.grid._update_size()
        self.grid.update()
        return loaded

    def select_tile(self, tile_id: int) -> None:
        """Seleciona programaticamente um tile de autotile válido."""
        self.grid.select_tile(tile_id)
