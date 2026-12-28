"""Paleta de tileset vertical baseada em PNG com rolagem e fallback seguro."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import (
    QColor,
    QMouseEvent,
    QPainter,
    QPen,
    QPixmap,
    QResizeEvent,
    QShowEvent,
)
from PySide6.QtWidgets import QScrollArea, QWidget

from core.autotile import (
    AUTOTILE_BLOCK_ROWS,
    AUTOTILE_COLS,
    LEGACY_AUTOTILE_BLOCK_ROWS,
    get_autotile_cell_coords,
    get_autotile_mask,
    get_terrain_index,
    is_autotile_id,
    make_autotile_id,
)
from core.map_data import DEFAULT_TILE_SIZE
from core.tileset import (
    TilesetSpec,
    get_tile_rect,
    validate_tileset_dimensions,
)

ROOT_DIR = Path(__file__).resolve().parent.parent


class QtAutotileCache:
    """Carrega uma folha de autotile infinita na vertical (4 colunas, blocos de 4 linhas)."""

    def __init__(self, tile_size: int = DEFAULT_TILE_SIZE) -> None:
        self.tile_size = tile_size
        self.pixmap: QPixmap | None = None
        self.terrain_count: int = 0
        self.is_fallback: bool = True
        self.is_legacy_16: bool = False
        self._tile_cache: dict[tuple[int, int], QPixmap] = {}

    def load(self, path: Path | str | None, tile_size: int | None = None) -> bool:
        """Carrega o PNG da folha de autotile. Retorna ``True`` se válido."""
        if tile_size is not None:
            self.tile_size = tile_size
        self._tile_cache.clear()
        self.pixmap = None
        self.terrain_count = 0
        self.is_fallback = True
        self.is_legacy_16 = False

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
        legacy_block_height = LEGACY_AUTOTILE_BLOCK_ROWS * self.tile_size
        if self.tile_size <= 0 or pixmap.width() != expected_width:
            return False

        if pixmap.height() >= block_height and pixmap.height() % block_height == 0:
            self.terrain_count = pixmap.height() // block_height
            self.is_legacy_16 = False
        elif pixmap.height() >= legacy_block_height and pixmap.height() % legacy_block_height == 0:
            self.terrain_count = pixmap.height() // legacy_block_height
            self.is_legacy_16 = True
        else:
            return False

        self.pixmap = pixmap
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

        col, row = get_autotile_cell_coords(terrain_index, mask, legacy_16=self.is_legacy_16)
        ts = self.tile_size
        sliced = self.pixmap.copy(col * ts, row * ts, ts, ts)
        self._tile_cache[key] = sliced
        return sliced


class QtTilesetCache:
    """Carrega um PNG de tileset em ``QPixmap`` e mantém cache de recortes."""

    def __init__(self, tile_size: int = DEFAULT_TILE_SIZE) -> None:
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
    """Widget interno que desenha a grade vertical unificada (autotiles + tiles fixos)."""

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
        self._display_cols: int | None = None
        self._update_size()

    @property
    def autotile_count(self) -> int:
        return self.cache.autotile_cache.terrain_count

    @property
    def fixed_tile_count(self) -> int:
        if self.cache.spec is not None:
            return self.cache.spec.total_tiles
        return self.fallback_tile_count

    @property
    def item_tile_ids(self) -> list[int]:
        autotiles = [make_autotile_id(k, 0) for k in range(self.autotile_count)]
        fixed = list(range(self.fixed_tile_count))
        return autotiles + fixed

    @property
    def source_cols(self) -> int:
        if self.cache.spec is not None:
            return self.cache.spec.cols
        return self.fallback_cols

    @property
    def display_cols(self) -> int:
        if self._display_cols is not None:
            return max(1, min(self.source_cols, self._display_cols))
        return max(1, self.source_cols)

    @property
    def cols(self) -> int:
        return self.display_cols

    @property
    def total_tiles(self) -> int:
        return self.autotile_count + self.fixed_tile_count

    @property
    def rows(self) -> int:
        c = max(1, self.display_cols)
        return (self.total_tiles + c - 1) // c

    def set_available_width(self, width: int) -> None:
        """Recalcula as colunas visíveis conforme a largura disponível sem rolagem horizontal."""
        ts = max(1, self.cache.tile_size)
        if width <= 0:
            new_cols = max(1, self.source_cols)
        else:
            new_cols = max(1, min(self.source_cols, width // ts))
        if new_cols != self._display_cols:
            self._display_cols = new_cols
            self._update_size()
            self.update()

    def _update_size(self) -> None:
        ts = self.cache.tile_size
        self.setFixedSize(self.display_cols * ts, max(1, self.rows) * ts)

    def index_of_tile_id(self, tile_id: int) -> int | None:
        """Retorna o índice linear na grade unificada para ``tile_id``, ou ``None``."""
        if is_autotile_id(tile_id):
            terrain_index = get_terrain_index(tile_id)
            if terrain_index is not None and 0 <= terrain_index < self.autotile_count:
                return terrain_index
            return None
        if 0 <= tile_id < self.fixed_tile_count:
            return self.autotile_count + tile_id
        return None

    def tile_id_at(self, x: float, y: float) -> int | None:
        ts = self.cache.tile_size
        if ts <= 0:
            return None
        cols = self.display_cols
        col = int(x // ts)
        row = int(y // ts)
        if col < 0 or col >= cols or row < 0 or row >= self.rows:
            return None
        idx = row * cols + col
        items = self.item_tile_ids
        if 0 <= idx < len(items):
            return items[idx]
        return None

    def select_tile(self, tile_id: int) -> None:
        if is_autotile_id(tile_id):
            terrain_index = get_terrain_index(tile_id)
            if terrain_index is None or not (0 <= terrain_index < self.autotile_count):
                return
            normalized_id = make_autotile_id(terrain_index, 0)
            self.selected_tile_id = normalized_id
            self.tile_selected.emit(normalized_id)
            self.update()
            return
        if 0 <= tile_id < self.fixed_tile_count:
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
        items = self.item_tile_ids
        for idx, tile_id in enumerate(items):
            col = idx % cols
            row = idx // cols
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
        sel_idx = self.index_of_tile_id(self.selected_tile_id)
        if sel_idx is not None:
            sel_col = sel_idx % cols
            sel_row = sel_idx // cols
            painter.setPen(QPen(QColor(255, 220, 60), 2))
            painter.drawRect(sel_col * ts + 1, sel_row * ts + 1, ts - 2, ts - 2)


class TilesetPalette(QScrollArea):
    """Paleta unificada vertical exibindo representantes de autotile e tiles fixos."""

    tile_selected = Signal(int)

    def __init__(
        self,
        tile_size: int = DEFAULT_TILE_SIZE,
        tileset_path: Path | str | None = None,
        autotile_path: Path | str | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWidgetResizable(False)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)

        self.cache = QtTilesetCache(tile_size=tile_size)
        self.grid = _TilesetGridWidget(self.cache, parent=self)
        self.grid.tile_selected.connect(self.tile_selected.emit)
        self.setWidget(self.grid)

        if tileset_path is not None:
            self.load_tileset(tileset_path, tile_size=tile_size)
        if autotile_path is not None:
            self.load_autotile(autotile_path, tile_size=tile_size)

    @property
    def display_cols(self) -> int:
        """Retorna a quantidade atual de colunas exibidas na paleta."""
        return self.grid.display_cols

    @property
    def autotile_count(self) -> int:
        """Retorna a quantidade de representantes de terreno de autotile no topo da paleta."""
        return self.grid.autotile_count

    @property
    def fixed_tile_count(self) -> int:
        """Retorna a quantidade de tiles fixos exibidos abaixo dos autotiles."""
        return self.grid.fixed_tile_count

    def _sync_grid_columns(self) -> None:
        avail_w = self.viewport().width()
        if avail_w > 0:
            self.grid.set_available_width(avail_w)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._sync_grid_columns()

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        self._sync_grid_columns()

    @property
    def is_fallback(self) -> bool:
        """Indica se o tileset fixo da paleta está operando em modo fallback seguro."""
        return self.cache.is_fallback

    @property
    def is_autotile_fallback(self) -> bool:
        """Indica se a folha de autotile da paleta está em modo fallback seguro."""
        return self.cache.autotile_cache.is_fallback

    @property
    def selected_tile_id(self) -> int:
        """Retorna o ID do tile atualmente selecionado."""
        return self.grid.selected_tile_id

    def load_tileset(self, path: Path | str | None, tile_size: int | None = None) -> bool:
        """Carrega (ou recarrega) o PNG de tiles fixos na paleta com fallback seguro."""
        was_autotile = is_autotile_id(self.grid.selected_tile_id)
        loaded = self.cache.load(path, tile_size=tile_size)
        self.grid._update_size()
        self._sync_grid_columns()
        if self.grid.index_of_tile_id(self.grid.selected_tile_id) is None:
            fallback_id = make_autotile_id(0, 0) if (was_autotile and self.autotile_count > 0) else 0
            self.grid.selected_tile_id = fallback_id
            self.tile_selected.emit(fallback_id)
        self.grid.update()
        return loaded

    def load_autotile(self, path: Path | str | None, tile_size: int | None = None) -> bool:
        """Carrega (ou recarrega) a folha de autotile na seção superior da paleta."""
        loaded = self.cache.load_autotile(path, tile_size=tile_size)
        self.grid._update_size()
        self._sync_grid_columns()
        if self.grid.index_of_tile_id(self.grid.selected_tile_id) is None:
            fallback_id = make_autotile_id(0, 0) if self.autotile_count > 0 else 0
            self.grid.selected_tile_id = fallback_id
            self.tile_selected.emit(fallback_id)
        self.grid.update()
        return loaded

    def select_tile(self, tile_id: int) -> None:
        """Seleciona programaticamente um tile válido (autotile ou fixo)."""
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
        self._display_cols: int | None = None
        self._update_size()

    @property
    def terrain_count(self) -> int:
        return self.cache.terrain_count

    @property
    def total_tiles(self) -> int:
        return self.terrain_count * 16

    @property
    def display_cols(self) -> int:
        if self._display_cols is not None:
            return max(1, min(AUTOTILE_COLS, self._display_cols))
        return AUTOTILE_COLS

    @property
    def cols(self) -> int:
        return self.display_cols

    @property
    def rows(self) -> int:
        c = max(1, self.display_cols)
        if self.total_tiles <= 0:
            return AUTOTILE_BLOCK_ROWS
        return max(AUTOTILE_BLOCK_ROWS, (self.total_tiles + c - 1) // c)

    def set_available_width(self, width: int) -> None:
        """Recalcula as colunas visíveis conforme a largura disponível sem rolagem horizontal."""
        ts = max(1, self.cache.tile_size)
        if width <= 0:
            new_cols = AUTOTILE_COLS
        else:
            new_cols = max(1, min(AUTOTILE_COLS, width // ts))
        if new_cols != self._display_cols:
            self._display_cols = new_cols
            self._update_size()
            self.update()

    def _update_size(self) -> None:
        ts = self.cache.tile_size
        self.setFixedSize(self.display_cols * ts, self.rows * ts)

    def tile_id_at(self, x: float, y: float) -> int | None:
        ts = self.cache.tile_size
        if ts <= 0 or self.terrain_count <= 0:
            return None
        cols = self.display_cols
        col = int(x // ts)
        row = int(y // ts)
        if col < 0 or col >= cols or row < 0:
            return None
        idx = row * cols + col
        if idx < 0 or idx >= self.total_tiles:
            return None
        terrain_index = idx // 16
        mask = idx % 16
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

        cols = self.display_cols
        for idx in range(self.total_tiles):
            terrain_index = idx // 16
            mask = idx % 16
            tid = make_autotile_id(terrain_index, mask)
            col = idx % cols
            row = idx // cols
            px = col * ts
            py = row * ts
            pm = self.cache.get_autotile_pixmap(tid)
            if pm is not None:
                painter.drawPixmap(px, py, pm)

        painter.setPen(QPen(QColor(65, 72, 82), 1))
        for c in range(cols + 1):
            painter.drawLine(c * ts, 0, c * ts, self.rows * ts)
        for r in range(self.rows + 1):
            painter.drawLine(0, r * ts, cols * ts, r * ts)

        sel_terrain = get_terrain_index(self.selected_tile_id)
        sel_mask = get_autotile_mask(self.selected_tile_id)
        if (
            sel_terrain is not None
            and sel_mask is not None
            and 0 <= sel_terrain < self.terrain_count
        ):
            sel_idx = sel_terrain * 16 + sel_mask
            sel_col = sel_idx % cols
            sel_row = sel_idx // cols
            painter.setPen(QPen(QColor(255, 220, 60), 2))
            painter.drawRect(sel_col * ts + 1, sel_row * ts + 1, ts - 2, ts - 2)


class AutotilePalette(QScrollArea):
    """Área rolável vertical exibindo blocos de autotile em 32×32 com transparência RGBA."""

    tile_selected = Signal(int)

    def __init__(
        self,
        tile_size: int = DEFAULT_TILE_SIZE,
        autotile_path: Path | str | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWidgetResizable(False)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)

        self.cache = QtAutotileCache(tile_size=tile_size)
        self.grid = _AutotileGridWidget(self.cache, parent=self)
        self.grid.tile_selected.connect(self.tile_selected.emit)
        self.setWidget(self.grid)

        if autotile_path is not None:
            self.load_autotile(autotile_path, tile_size=tile_size)

    @property
    def display_cols(self) -> int:
        """Retorna a quantidade atual de colunas exibidas na paleta de autotile."""
        return self.grid.display_cols

    def _sync_grid_columns(self) -> None:
        avail_w = self.viewport().width()
        if avail_w > 0:
            self.grid.set_available_width(avail_w)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._sync_grid_columns()

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        self._sync_grid_columns()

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
        self._sync_grid_columns()
        self.grid.update()
        return loaded

    def select_tile(self, tile_id: int) -> None:
        """Seleciona programaticamente um tile de autotile válido."""
        self.grid.select_tile(tile_id)
