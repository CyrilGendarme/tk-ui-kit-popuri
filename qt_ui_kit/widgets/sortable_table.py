"""Model-backed sortable table (Qt counterpart of tk SortableTreeview)."""

from __future__ import annotations

import itertools
import re
from typing import Any, Callable, Iterable, Optional, Sequence

from PyQt6.QtCore import (
    QAbstractTableModel,
    QItemSelection,
    QItemSelectionModel,
    QModelIndex,
    QSize,
    Qt,
    pyqtSignal,
)
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QAbstractItemView, QHeaderView, QTableView, QVBoxLayout, QWidget

_DIGITS = re.compile(r"(\d+)")
_SELECT_MODES = {
    "browse": QAbstractItemView.SelectionMode.SingleSelection,
    "extended": QAbstractItemView.SelectionMode.ExtendedSelection,
    "none": QAbstractItemView.SelectionMode.NoSelection,
}


def natural_sort_key(value: Any) -> tuple:
    """Sort key: numbers numerically, then text naturally ("t2" < "t10"), then empty values."""
    if value is None:
        return (2, ())
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return (0, float(value))
    text = str(value).strip()
    if not text:
        return (2, ())
    try:
        return (0, float(text))
    except ValueError:
        pass
    parts = _DIGITS.split(text.lower())
    return (1, tuple(int(part) if i % 2 else part for i, part in enumerate(parts)))


def heading_text(column: str) -> str:
    """Readable heading for a column name: 'yt_best_title' -> 'yt best title'."""
    return column.replace("_", " ")


def _display(value: Any) -> str:
    return "" if value is None else str(value)


class _TableModel(QAbstractTableModel):
    def __init__(self, columns: Sequence[str], editable: set[str], parent: QWidget) -> None:
        super().__init__(parent)
        self.columns = list(columns)
        self.editable = editable
        self.ids: list[str] = []
        self.values: dict[str, list[Any]] = {}
        self.tags: dict[str, tuple[str, ...]] = {}
        self.tag_colours: dict[str, tuple[QColor | None, QColor | None]] = {}
        self.sort_column: Optional[str] = None
        self.sort_reverse = False
        self.on_edit: Callable[[str, str, str], None] | None = None
        self._row_of: dict[str, int] = {}

    # ── Qt model API ─────────────────────────────────────────────────────
    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:  # noqa: N802
        return 0 if parent.isValid() else len(self.ids)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:  # noqa: N802
        return 0 if parent.isValid() else len(self.columns)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid():
            return None
        item_id = self.ids[index.row()]
        if role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole):
            row = self.values[item_id]
            return _display(row[index.column()]) if index.column() < len(row) else ""
        if role in (Qt.ItemDataRole.ForegroundRole, Qt.ItemDataRole.BackgroundRole):
            slot = 0 if role == Qt.ItemDataRole.ForegroundRole else 1
            for tag in self.tags.get(item_id, ()):
                colour = self.tag_colours.get(tag, (None, None))[slot]
                if colour is not None:
                    return colour
        return None

    def headerData(  # noqa: N802
        self, section: int, orientation: Qt.Orientation, role: int = Qt.ItemDataRole.DisplayRole
    ) -> Any:
        if orientation != Qt.Orientation.Horizontal or role != Qt.ItemDataRole.DisplayRole:
            return None
        name = self.columns[section]
        text = heading_text(name)
        if name == self.sort_column:
            text += " ▼" if self.sort_reverse else " ▲"
        return text

    def flags(self, index: QModelIndex) -> Qt.ItemFlag:
        flags = super().flags(index)
        if index.isValid() and self.columns[index.column()] in self.editable:
            flags |= Qt.ItemFlag.ItemIsEditable
        return flags

    def setData(self, index: QModelIndex, value: Any, role: int = Qt.ItemDataRole.EditRole) -> bool:  # noqa: N802
        if role != Qt.ItemDataRole.EditRole or not index.isValid():
            return False
        item_id = self.ids[index.row()]
        row = self.values[item_id]
        if index.column() >= len(row):
            row.extend([""] * (index.column() + 1 - len(row)))
        row[index.column()] = str(value)
        self.dataChanged.emit(index, index)
        if self.on_edit is not None:
            self.on_edit(item_id, self.columns[index.column()], str(value))
        return True

    # ── Row bookkeeping ──────────────────────────────────────────────────
    def row_of(self, item_id: str) -> int:
        if len(self._row_of) != len(self.ids):
            self._row_of = {iid: row for row, iid in enumerate(self.ids)}
        return self._row_of.get(item_id, -1)

    def append(self, rows: list[tuple[str, list[Any], tuple[str, ...]]]) -> None:
        if not rows:
            return
        start = len(self.ids)
        self.beginInsertRows(QModelIndex(), start, start + len(rows) - 1)
        for item_id, values, tags in rows:
            self._row_of[item_id] = len(self.ids)
            self.ids.append(item_id)
            self.values[item_id] = values
            self.tags[item_id] = tags
        self.endInsertRows()

    def remove(self, item_ids: Iterable[str]) -> None:
        doomed = {iid for iid in item_ids if iid in self.values}
        if not doomed:
            return
        self.beginResetModel()
        self.ids = [iid for iid in self.ids if iid not in doomed]
        for iid in doomed:
            del self.values[iid]
            self.tags.pop(iid, None)
        self._row_of = {}
        self.endResetModel()

    def reset(self) -> None:
        self.beginResetModel()
        self.ids, self.values, self.tags, self._row_of = [], {}, {}, {}
        self.endResetModel()

    def reorder(self, key: Callable[[str], Any], reverse: bool) -> None:
        """Sort rows in place, keeping selection and current index on the same items."""
        self.layoutAboutToBeChanged.emit()
        old_ids = list(self.ids)
        self.ids.sort(key=key, reverse=reverse)
        self._row_of = {iid: row for row, iid in enumerate(self.ids)}
        old_indexes = self.persistentIndexList()
        new_indexes = [
            self.index(self._row_of[old_ids[index.row()]], index.column()) for index in old_indexes
        ]
        self.changePersistentIndexList(old_indexes, new_indexes)
        self.layoutChanged.emit()


class SortableTable(QWidget):
    """Sortable, model-backed table (Qt counterpart of tk SortableTreeview).

    `columns` is a list of (name, width) pairs; headings show the name with
    underscores as spaces. Clicking a heading sorts by that column (natural /
    numeric order; per-column key with `set_sort_function`), clicking again
    reverses. When `on_sort` is given, the table only updates the heading
    arrow and calls `on_sort(column)`: the caller re-sorts (tk behaviour).

    Rows are addressed by string ids (`insert` returns one). Signals:
    `selection_changed(list[id])`, `activated(id)` (double-click / Enter),
    `cell_edited(id, column, text)` for `editable_columns` (double-click
    to edit), `sorted(column, reverse)`.
    """

    selection_changed = pyqtSignal(list)
    activated = pyqtSignal(str)
    cell_edited = pyqtSignal(str, str, str)
    sorted = pyqtSignal(str, bool)

    def __init__(
        self,
        columns: Sequence[tuple[str, int]],
        selectmode: str = "browse",
        height: int = 15,
        on_sort: Optional[Callable[[str], None]] = None,
        editable_columns: Optional[Iterable[str]] = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        if selectmode not in _SELECT_MODES:
            raise ValueError(f"selectmode must be one of {tuple(_SELECT_MODES)}")
        self.columns: dict[str, int] = {name: width for name, width in columns}
        self.on_sort = on_sort
        self._height_rows = height
        self._sort_functions: dict[str, Callable[[Any], Any]] = {}
        self._id_counter = itertools.count(1)

        self.model = _TableModel(list(self.columns), set(editable_columns or ()), self)
        self.model.on_edit = self.cell_edited.emit

        self.view = QTableView()
        self.view.setModel(self.model)
        self.view.setShowGrid(False)
        self.view.setWordWrap(False)
        self.view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.view.setSelectionMode(_SELECT_MODES[selectmode])
        self.view.setEditTriggers(
            QAbstractItemView.EditTrigger.DoubleClicked | QAbstractItemView.EditTrigger.EditKeyPressed
        )
        self.view.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.view.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.view.setTextElideMode(Qt.TextElideMode.ElideRight)

        rows = self.view.verticalHeader()
        rows.hide()
        rows.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        rows.setDefaultSectionSize(max(30, int(self.view.fontMetrics().lineSpacing() * 1.9)))

        header = self.view.horizontalHeader()
        header.setSectionsClickable(True)
        header.setHighlightSections(False)
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        header.setStretchLastSection(True)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        for section, width in enumerate(self.columns.values()):
            header.resizeSection(section, width)
        header.sectionClicked.connect(self._on_heading_clicked)

        self.view.selectionModel().selectionChanged.connect(self._emit_selection)
        self.view.activated.connect(self._on_activated)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.view)

    # ── Sorting ──────────────────────────────────────────────────────────
    @property
    def sort_column(self) -> Optional[str]:
        return self.model.sort_column

    @property
    def sort_reverse(self) -> bool:
        return self.model.sort_reverse

    def set_sort_function(self, column: str, sort_func: Callable[[Any], Any]) -> None:
        """Use `sort_func(value) -> key` for `column` instead of natural order."""
        self._sort_functions[column] = sort_func

    def get_sort_function(self, column: str) -> Optional[Callable[[Any], Any]]:
        return self._sort_functions.get(column)

    def sort_by(self, column: str, reverse: bool = False) -> None:
        """Sort by `column` (heading arrow included). Delegates to `on_sort` when set."""
        if column not in self.columns:
            raise KeyError(column)
        self.model.sort_column = column
        self.model.sort_reverse = reverse
        self.model.headerDataChanged.emit(Qt.Orientation.Horizontal, 0, len(self.columns) - 1)
        if self.on_sort is not None:
            self.on_sort(column)
        else:
            self._sort_rows()
        self.sorted.emit(column, reverse)

    def resort(self) -> None:
        """Re-apply the current sort (after inserting or updating rows)."""
        if self.model.sort_column is not None and self.on_sort is None:
            self._sort_rows()

    def _on_heading_clicked(self, section: int) -> None:
        column = self.model.columns[section]
        reverse = not self.model.sort_reverse if column == self.model.sort_column else False
        self.sort_by(column, reverse)

    def _sort_rows(self) -> None:
        column = self.model.sort_column
        if column is None:
            return
        col = self.model.columns.index(column)
        key_fn = self._sort_functions.get(column, natural_sort_key)
        values = self.model.values

        def key(item_id: str) -> Any:
            row = values[item_id]
            return key_fn(row[col] if col < len(row) else None)

        self.model.reorder(key, self.model.sort_reverse)

    # ── Rows ─────────────────────────────────────────────────────────────
    def _new_id(self, item_id: Any) -> str:
        if item_id is None:
            while True:
                candidate = f"I{next(self._id_counter):05X}"
                if candidate not in self.model.values:
                    return candidate
        key = str(item_id)
        if key in self.model.values:
            raise ValueError(f"item id {key!r} already exists")
        return key

    def insert(
        self,
        values: Sequence[Any],
        item_id: Any = None,
        tags: Optional[Iterable[str]] = None,
    ) -> str:
        """Append a row and return its id (generated unless `item_id` is given)."""
        new_id = self._new_id(item_id)
        self.model.append([(new_id, list(values), tuple(tags or ()))])
        return new_id

    def insert_many(
        self,
        rows: Iterable[Sequence[Any]],
        item_ids: Optional[Iterable[Any]] = None,
    ) -> list[str]:
        """Append many rows in one model update (fast path for large tables)."""
        rows = list(rows)
        ids_in = list(item_ids) if item_ids is not None else [None] * len(rows)
        if len(ids_in) != len(rows):
            raise ValueError("item_ids and rows differ in length")
        batch: list[tuple[str, list[Any], tuple[str, ...]]] = []
        seen: set[str] = set()
        for values, wanted in zip(rows, ids_in):
            new_id = self._new_id(wanted)
            if new_id in seen:
                raise ValueError(f"item id {new_id!r} given twice")
            seen.add(new_id)
            batch.append((new_id, list(values), ()))
        self.model.append(batch)
        return [entry[0] for entry in batch]

    def delete(self, *item_ids: str) -> None:
        """Remove rows."""
        self.model.remove(item_ids)

    def clear(self) -> None:
        """Remove all rows."""
        self.model.reset()

    def update_item(
        self,
        item_id: str,
        values: Optional[Sequence[Any]] = None,
        tags: Optional[Iterable[str]] = None,
    ) -> None:
        """Replace a row's values and/or tags."""
        row = self.model.row_of(item_id)
        if row < 0:
            raise KeyError(item_id)
        if values is not None:
            self.model.values[item_id] = list(values)
        if tags is not None:
            self.model.tags[item_id] = tuple(tags)
        self.model.dataChanged.emit(
            self.model.index(row, 0), self.model.index(row, len(self.columns) - 1)
        )

    def item(self, item_id: str, option: Optional[str] = None) -> Any:
        """{"values": tuple, "tags": tuple} for a row, or one of them with `option`."""
        if item_id not in self.model.values:
            raise KeyError(item_id)
        data = {"values": tuple(self.model.values[item_id]), "tags": self.model.tags[item_id]}
        return data[option] if option else data

    def exists(self, item_id: str) -> bool:
        return item_id in self.model.values

    def get_children(self) -> tuple[str, ...]:
        """All row ids in display order."""
        return tuple(self.model.ids)

    def tag_configure(
        self, tag: str, foreground: Optional[str] = None, background: Optional[str] = None
    ) -> None:
        """Colour rows carrying `tag` (like Treeview.tag_configure)."""
        self.model.tag_colours[tag] = (
            QColor(foreground) if foreground else None,
            QColor(background) if background else None,
        )
        if self.model.ids:
            self.model.dataChanged.emit(
                self.model.index(0, 0),
                self.model.index(len(self.model.ids) - 1, len(self.columns) - 1),
            )

    # ── Selection ────────────────────────────────────────────────────────
    def get_selection(self) -> list[str]:
        """Selected row ids in display order."""
        rows = sorted(index.row() for index in self.view.selectionModel().selectedRows())
        return [self.model.ids[row] for row in rows]

    def selection_set(self, item_ids: Iterable[str] | str) -> None:
        """Select exactly these rows (emits selection_changed)."""
        if isinstance(item_ids, str):
            item_ids = [item_ids]
        selection = QItemSelection()
        last = len(self.columns) - 1
        for item_id in item_ids:
            row = self.model.row_of(item_id)
            if row >= 0:
                selection.select(self.model.index(row, 0), self.model.index(row, last))
        flags = QItemSelectionModel.SelectionFlag.ClearAndSelect | QItemSelectionModel.SelectionFlag.Rows
        self.view.selectionModel().select(selection, flags)

    def selection_remove(self, *item_ids: str) -> None:
        """Deselect these rows."""
        flags = QItemSelectionModel.SelectionFlag.Deselect | QItemSelectionModel.SelectionFlag.Rows
        for item_id in item_ids:
            row = self.model.row_of(item_id)
            if row >= 0:
                self.view.selectionModel().select(self.model.index(row, 0), flags)

    def see(self, item_id: str) -> None:
        """Scroll so the row is visible."""
        row = self.model.row_of(item_id)
        if row >= 0:
            self.view.scrollTo(self.model.index(row, 0))

    def focus_set(self) -> None:
        self.view.setFocus()

    def _emit_selection(self, *_args: Any) -> None:
        self.selection_changed.emit(self.get_selection())

    def _on_activated(self, index: QModelIndex) -> None:
        if index.isValid():
            self.activated.emit(self.model.ids[index.row()])

    def sizeHint(self) -> QSize:  # noqa: N802 (Qt API)
        header = self.view.horizontalHeader().sizeHint().height()
        rows = self.view.verticalHeader().defaultSectionSize() * self._height_rows
        return QSize(sum(self.columns.values()), header + rows + 2)
