"""Searchable, sortable, optionally editable list of objects (tk TracksList)."""

from __future__ import annotations

import re
from typing import Any, Callable, Dict, List, Optional, Tuple

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QVBoxLayout, QWidget

from ..theme import SPACE_SM, SPACE_XS
from .search_bar import SearchBar
from .sortable_table import SortableTable

# Any object exposing an ``id`` attribute plus the attributes named in ``columns``.
Track = Any

# Default column width when not specified.
_DEFAULT_WIDTH = 200


def _attr_as_str(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "☑" if value else "☐"
    if isinstance(value, list):
        return ", ".join(str(v) for v in value)
    return str(value)


def _sort_key_value(value: Any) -> tuple:
    """Return a stable sort key that preserves numeric ordering when possible."""
    if value is None:
        return (2, "")

    if isinstance(value, (int, float)):
        return (0, float(value))

    if isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            return (2, "")
        try:
            return (0, float(stripped))
        except ValueError:
            return (1, stripped.lower())

    return (1, str(value).lower())


class TracksList(QWidget):
    """Generic list of objects (rows) with a global search box.

    Same API and behaviour as ``tk_ui_kit.widgets.TracksList``.

    Parameters
    ----------
    columns
        Ordered list of attribute names to display, each optionally paired
        with a pixel width: ``[("name", 260), "artist", ("album", 160)]``.
        Plain strings get 200 px. A ``date_added`` column is appended when
        missing.
    filter
        Initial filter mapping ``{attribute_name: regex_pattern}``; every
        object must match all patterns (AND), case-insensitive.
    on_select
        Called with the first selected object (or None) when the selection
        changes and after every re-render. Signal: ``selection_changed``.
    on_filter_changed
        Called with the visible objects after each filter/search.
        Signal: ``tracks_filtered``.
    on_cell_edited
        Called with ``(obj, attr, coerced_value)`` after an inline edit.
        Signal: ``cell_edited``.
    multiselect
        Extended (ctrl/shift) selection instead of single.
    editable_columns
        Attribute names editable by double-click. The text is coerced like
        tk: ``year`` -> int, ``bpm`` -> float, list attributes -> list split
        on commas, anything else -> stripped str. An edit that cannot be
        coerced is rejected and the cell reverts.
    tree_height
        Preferred number of visible rows.
    """

    selection_changed = pyqtSignal(object)
    tracks_filtered = pyqtSignal(list)
    cell_edited = pyqtSignal(object, str, object)

    def __init__(
        self,
        columns: List[str | Tuple[str, int]],
        filter: Optional[Dict[str, str]] = None,
        on_select: Optional[Callable[[Optional[Track]], None]] = None,
        on_filter_changed: Optional[Callable[[List[Track]], None]] = None,
        on_cell_edited: Optional[Callable[[Track, str, Any], None]] = None,
        multiselect: bool = False,
        editable_columns: Optional[set[str]] = None,
        tree_height: int = 20,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)

        self._column_defs: List[Tuple[str, int]] = self._parse_columns(columns)
        self._filter: Dict[str, str] = dict(filter) if filter else {}
        self.on_select = on_select
        self.on_filter_changed = on_filter_changed
        self.on_cell_edited = on_cell_edited
        self._multiselect = multiselect
        self._editable_columns = set(editable_columns or set())

        self._all_tracks: List[Track] = []
        self._filtered_tracks: List[Track] = []
        self._item_to_track: Dict[str, Track] = {}
        self._track_to_item: Dict[str, str] = {}
        self.selected_track: Optional[Track] = None
        self.selected_tracks: List[Track] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(SPACE_XS)

        self._search_bar = SearchBar(
            on_search=self._on_global_search,
            placeholder="Search all columns…",
        )
        search_row = QVBoxLayout()
        search_row.setContentsMargins(SPACE_XS, SPACE_SM, SPACE_XS, 0)
        search_row.addWidget(self._search_bar)
        layout.addLayout(search_row)

        self._tree = SortableTable(
            columns=self._column_defs,
            selectmode="extended" if multiselect else "browse",
            height=tree_height,
            on_sort=self._on_sort,
            editable_columns=self._editable_columns,
        )
        self._tree.selection_changed.connect(self._on_row_selected)
        self._tree.cell_edited.connect(self._on_cell_edited)
        layout.addWidget(self._tree, 1)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _parse_columns(columns) -> List[Tuple[str, int]]:
        result = []
        for col in columns:
            if isinstance(col, tuple):
                result.append((col[0], col[1]))
            else:
                result.append((col, _DEFAULT_WIDTH))
        if not any(attr == "date_added" for attr, _width in result):
            result.append(("date_added", 120))
        return result

    def _matches_filter(self, track: Track) -> bool:
        for attr, pattern in self._filter.items():
            if not pattern:
                continue
            value = _attr_as_str(getattr(track, attr, None))
            try:
                if not re.search(pattern, value, re.IGNORECASE):
                    return False
            except re.error:
                # Treat malformed regex as a plain substring match.
                if pattern.lower() not in value.lower():
                    return False
        return True

    def _row_values(self, track: Track) -> Tuple:
        return tuple(_attr_as_str(getattr(track, attr, None)) for attr, _ in self._column_defs)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    @property
    def table(self) -> SortableTable:
        """The underlying SortableTable."""
        return self._tree

    @property
    def search_bar(self) -> SearchBar:
        """The global search bar."""
        return self._search_bar

    def set_tracks(self, tracks: List[Track]) -> None:
        """Replace the full track list and refresh the view."""
        self._all_tracks = tracks
        self._apply_filter_and_search()

    def get_tracks(self) -> List[Track]:
        """Return the full (unfiltered) track list."""
        return list(self._all_tracks)

    def get_visible_tracks(self) -> List[Track]:
        """Return the filtered tracks in display order."""
        return [self._item_to_track[item_id] for item_id in self._tree.get_children()]

    def set_filter(self, filter: Dict[str, str]) -> None:
        """Replace the attribute filter dict and refresh.

        Each value is treated as a regex pattern; empty string = no filter.
        """
        self._filter = dict(filter)
        self._apply_filter_and_search()

    def update_filter(self, **kwargs: str) -> None:
        """Update individual filter attributes without replacing the whole dict."""
        self._filter.update(kwargs)
        self._apply_filter_and_search()

    def clear_filter(self) -> None:
        """Remove all attribute filters and refresh."""
        self._filter.clear()
        self._apply_filter_and_search()

    def get_selected_tracks(self) -> List[Track]:
        """Return the currently selected tracks in display order."""
        return list(self.selected_tracks)

    def select_tracks(self, tracks: List[Track]) -> None:
        """Select the given (visible) tracks."""
        self._tree.selection_set(
            [self._track_to_item[str(t.id)] for t in tracks if str(t.id) in self._track_to_item]
        )

    def sort_by(self, attr: str, reverse: bool = False) -> None:
        """Sort by an attribute column, as a heading click would."""
        self._tree.sort_by(attr, reverse)

    # ------------------------------------------------------------------
    # Internal display logic
    # ------------------------------------------------------------------

    def _apply_filter_and_search(self) -> None:
        """Combine attribute filter + search bar text, then render."""
        search_text = self._search_bar.get_text().strip().lower()

        result: List[Track] = []
        for track in self._all_tracks:
            if not self._matches_filter(track):
                continue
            if search_text and not self._matches_search(track, search_text):
                continue
            result.append(track)

        self._filtered_tracks = result
        self._render(result)
        if self.on_filter_changed:
            self.on_filter_changed(list(result))
        self.tracks_filtered.emit(list(result))

    def _matches_search(self, track: Track, query: str) -> bool:
        """Return True if ``query`` appears in any displayed column value."""
        for attr, _ in self._column_defs:
            if query in _attr_as_str(getattr(track, attr, None)).lower():
                return True
        return False

    def _render(self, tracks: List[Track]) -> None:
        self._tree.clear()
        self._item_to_track.clear()
        self._track_to_item.clear()
        # Rows are rebuilt from scratch, so any previous selection is stale.
        self.selected_track = None
        self.selected_tracks = []

        sort_col = self._tree.sort_column
        if sort_col:
            attr = sort_col  # column name == Track attribute name
            tracks = sorted(
                tracks,
                key=lambda t: _sort_key_value(getattr(t, attr, None)),
                reverse=self._tree.sort_reverse,
            )

        item_ids = self._tree.insert_many([self._row_values(track) for track in tracks])
        for item_id, track in zip(item_ids, tracks):
            self._item_to_track[item_id] = track
            self._track_to_item[str(track.id)] = item_id

        self._notify_selection()

    # ------------------------------------------------------------------
    # Event handlers
    # ------------------------------------------------------------------

    def _on_global_search(self, _text: str) -> None:
        self._apply_filter_and_search()

    def _on_sort(self, _column: str) -> None:
        self._render(self._filtered_tracks)

    def _on_row_selected(self, item_ids: List[str]) -> None:
        self.selected_tracks = [
            self._item_to_track[item_id] for item_id in item_ids if item_id in self._item_to_track
        ]
        self.selected_track = self.selected_tracks[0] if self.selected_tracks else None
        self._notify_selection()

    def _notify_selection(self) -> None:
        if self.on_select:
            self.on_select(self.selected_track)
        self.selection_changed.emit(self.selected_track)

    def _on_cell_edited(self, item_id: str, attr: str, raw_value: str) -> None:
        track = self._item_to_track.get(item_id)
        if track is None:
            return
        try:
            coerced_value = self._coerce_attr_value(track, attr, raw_value)
        except ValueError:
            # Rejected edit: show the stored value again.
            self._tree.update_item(item_id, values=self._row_values(track))
            return
        setattr(track, attr, coerced_value)
        self._tree.update_item(item_id, values=self._row_values(track))
        if self.on_cell_edited:
            self.on_cell_edited(track, attr, coerced_value)
        self.cell_edited.emit(track, attr, coerced_value)

    @staticmethod
    def _coerce_attr_value(track: Track, attr: str, raw_value: str) -> Any:
        text = raw_value.strip()
        current_value = getattr(track, attr, None)

        if attr == "year":
            return int(text) if text else None
        if attr == "bpm":
            return float(text) if text else None
        if isinstance(current_value, list):
            return [part.strip() for part in text.split(",") if part.strip()]
        return text
