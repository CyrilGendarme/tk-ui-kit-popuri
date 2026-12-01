"""Field that opens a searchable checklist dialog (your-sets MultiSelectCombobox)."""

from __future__ import annotations

from typing import Callable, Dict, List, Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFrame,
    QHBoxLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..theme import SPACE_MD, SPACE_SM, SPACE_XS, dim_label, set_variant

_NONE_SELECTED = "(none selected)"


class MultiSelectDialog(QDialog):
    """Modal checklist with a filter box, (de)select-all and optional presets."""

    def __init__(
        self,
        values: List[str],
        selected: List[str],
        presets: Optional[Dict[str, List[str]]] = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Select Options")
        self.resize(720, 600)
        self._total = len(values)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(SPACE_MD, SPACE_MD, SPACE_MD, SPACE_MD)
        layout.setSpacing(SPACE_SM)

        self.info_label = dim_label(f"Select from {self._total} options:")
        layout.addWidget(self.info_label)

        self.filter_edit = QLineEdit()
        self.filter_edit.setPlaceholderText("Filter…")
        self.filter_edit.setClearButtonEnabled(True)
        self.filter_edit.textChanged.connect(self._apply_filter)
        layout.addWidget(self.filter_edit)

        self.list = QListWidget()
        chosen = set(selected)
        for value in sorted(values):
            item = QListWidgetItem(value)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if value in chosen else Qt.CheckState.Unchecked)
            self.list.addItem(item)
        self.list.itemActivated.connect(self._toggle)
        layout.addWidget(self.list, 1)

        row = QHBoxLayout()
        row.setSpacing(SPACE_XS)
        select_all = QPushButton("Select All")
        select_all.clicked.connect(lambda: self._set_visible(Qt.CheckState.Checked))
        deselect_all = QPushButton("Deselect All")
        deselect_all.clicked.connect(lambda: self._set_visible(Qt.CheckState.Unchecked))
        row.addWidget(select_all)
        row.addWidget(deselect_all)
        row.addStretch(1)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        set_variant(buttons.button(QDialogButtonBox.StandardButton.Ok), "accent")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        row.addWidget(buttons)

        if presets:
            separator = QFrame()
            separator.setFrameShape(QFrame.Shape.HLine)
            layout.addWidget(separator)
            layout.addWidget(dim_label("Presets:"))
            preset_row = QHBoxLayout()
            preset_row.setSpacing(SPACE_XS)
            for name, preset_values in presets.items():
                button = QPushButton(name)
                button.clicked.connect(lambda _c=False, v=preset_values: self.apply_preset(v))
                preset_row.addWidget(button)
            preset_row.addStretch(1)
            layout.addLayout(preset_row)
        layout.addLayout(row)
        self.filter_edit.setFocus()

    def _items(self) -> List[QListWidgetItem]:
        return [self.list.item(row) for row in range(self.list.count())]

    def _apply_filter(self, text: str) -> None:
        needle = text.lower()
        visible = 0
        for item in self._items():
            hidden = bool(needle) and needle not in item.text().lower()
            item.setHidden(hidden)
            visible += not hidden
        self.info_label.setText(f"Showing {visible} of {self._total} options:")

    def _set_visible(self, state: Qt.CheckState) -> None:
        for item in self._items():
            if not item.isHidden():
                item.setCheckState(state)

    @staticmethod
    def _toggle(item: QListWidgetItem) -> None:
        checked = item.checkState() == Qt.CheckState.Checked
        item.setCheckState(Qt.CheckState.Unchecked if checked else Qt.CheckState.Checked)

    def apply_preset(self, values: List[str]) -> None:
        """Check exactly the preset's values."""
        wanted = set(values)
        for item in self._items():
            item.setCheckState(Qt.CheckState.Checked if item.text() in wanted else Qt.CheckState.Unchecked)

    def selected_values(self) -> List[str]:
        return [item.text() for item in self._items() if item.checkState() == Qt.CheckState.Checked]


class MultiSelectCombobox(QWidget):
    """Input-like field listing the selected values; click to pick in a dialog.

    Shows up to `max_display_items` names then "... (+N more)"; the tooltip
    lists all of them. `on_change(selected)` is called and
    `selection_changed(list)` emitted when the dialog is confirmed.
    `presets` maps a button name to the values it selects.
    """

    selection_changed = pyqtSignal(list)

    def __init__(
        self,
        values: List[str],
        on_change: Optional[Callable[[List[str]], None]] = None,
        max_display_items: int = 3,
        presets: Optional[Dict[str, List[str]]] = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.values = list(values)
        self.selected_values: List[str] = []
        self.on_change = on_change
        self.max_display_items = max_display_items
        self.presets = presets or {}

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.field = QPushButton(_NONE_SELECTED)
        self.field.setObjectName("MultiSelectField")
        self.field.setCursor(Qt.CursorShape.PointingHandCursor)
        self.field.clicked.connect(self.open_dialog)
        layout.addWidget(self.field)
        self._update_label()

    def open_dialog(self) -> None:
        """Open the selection dialog (modal)."""
        if not self.values:
            QMessageBox.information(self, "No Options", "No options available.")
            return
        dialog = MultiSelectDialog(self.values, self.selected_values, self.presets, self.window())
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._commit(dialog.selected_values())

    def _commit(self, selected: List[str]) -> None:
        self.selected_values = selected
        self._update_label()
        if self.on_change:
            self.on_change(self.get_selected())
        self.selection_changed.emit(self.get_selected())

    def _update_label(self) -> None:
        chosen = sorted(self.selected_values)
        if not chosen:
            text = _NONE_SELECTED
        elif len(chosen) <= self.max_display_items:
            text = ", ".join(chosen)
        else:
            shown = ", ".join(chosen[: self.max_display_items])
            text = f"{shown} ... (+{len(chosen) - self.max_display_items} more)"
        self.field.setText(text)
        self.field.setProperty("empty", not chosen)
        self.field.style().unpolish(self.field)
        self.field.style().polish(self.field)
        tooltip = ""
        if len(chosen) > self.max_display_items:
            tooltip = f"Selected ({len(chosen)}):\n" + "\n".join(f"• {item}" for item in chosen)
        self.field.setToolTip(tooltip)

    def get_selected(self) -> List[str]:
        """Selected values."""
        return self.selected_values.copy()

    def set_values(self, values: List[str]) -> None:
        """Replace the available values (drops selected values that disappear)."""
        self.values = list(values)
        self.selected_values = [v for v in self.selected_values if v in self.values]
        self._update_label()

    def set_selected(self, values: List[str]) -> None:
        """Select these values (unknown ones are ignored). No callback."""
        self.selected_values = [v for v in values if v in self.values]
        self._update_label()
