"""Min / max text inputs (your-sets RangeInput)."""

from __future__ import annotations

from typing import Optional, Tuple

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QWidget

from ..theme import SPACE_SM, set_role


class RangeInput(QWidget):
    """`[label] [min] to [max] (help)`; empty fields mean "no limit".

    `label` is shown only when non-empty (the tk version never showed it).
    Signal: `range_changed(object)` with the `get_range()` tuple.
    """

    range_changed = pyqtSignal(object)

    def __init__(
        self,
        label: str = "",
        width: int = 10,
        help_text: str = "(empty = no limit)",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(SPACE_SM)
        if label:
            layout.addWidget(QLabel(label))

        self.min_entry = QLineEdit()
        self.max_entry = QLineEdit()
        char = self.min_entry.fontMetrics().averageCharWidth()
        for entry in (self.min_entry, self.max_entry):
            entry.setFixedWidth(char * width + 24)
            entry.textChanged.connect(lambda _t: self.range_changed.emit(self.get_range()))
        layout.addWidget(self.min_entry)
        layout.addWidget(QLabel("to"))
        layout.addWidget(self.max_entry)

        if help_text:
            help_label = QLabel(help_text)
            set_role(help_label, "dim")
            layout.addWidget(help_label)
        layout.addStretch(1)

    def get_range(self) -> Tuple[Optional[str], Optional[str]]:
        """(min, max) as stripped strings, None when empty."""
        min_val = self.min_entry.text().strip()
        max_val = self.max_entry.text().strip()
        return (min_val or None, max_val or None)

    def set_range(self, min_val: str = "", max_val: str = "") -> None:
        self.min_entry.setText(min_val or "")
        self.max_entry.setText(max_val or "")

    def clear(self) -> None:
        """Clear both inputs."""
        self.set_range()
