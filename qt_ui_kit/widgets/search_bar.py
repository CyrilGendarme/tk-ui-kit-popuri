"""Search entry that reports every text change (tk SearchBar)."""

from __future__ import annotations

from typing import Callable, Optional

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QWidget

from ..theme import SPACE_SM


class SearchBar(QWidget):
    """Optional label + QLineEdit with a clear button.

    `on_search(text)` is called and `text_changed(text)` emitted on every change.
    `width` is the minimum entry width in characters.
    """

    text_changed = pyqtSignal(str)

    def __init__(
        self,
        on_search: Optional[Callable[[str], None]] = None,
        placeholder: str = "Search...",
        width: int = 30,
        label: str = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.on_search = on_search

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(SPACE_SM)

        self.label: QLabel | None = None
        if label:
            self.label = QLabel(label)
            layout.addWidget(self.label)

        self.entry = QLineEdit()
        self.entry.setPlaceholderText(placeholder)
        self.entry.setClearButtonEnabled(True)
        self.entry.setMinimumWidth(self.entry.fontMetrics().averageCharWidth() * width)
        self.entry.textChanged.connect(self._on_text_changed)
        layout.addWidget(self.entry, 1)

    def _on_text_changed(self, text: str) -> None:
        if self.on_search:
            self.on_search(text)
        self.text_changed.emit(text)

    def get_text(self) -> str:
        """Current search text."""
        return self.entry.text()

    def set_text(self, text: str) -> None:
        """Replace the search text (fires the callback and signal)."""
        self.entry.setText(text)

    def clear(self) -> None:
        """Clear the search text (fires the callback and signal)."""
        self.entry.clear()
