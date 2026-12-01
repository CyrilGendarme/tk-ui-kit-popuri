"""Log-scale min/max range picker with an enable switch (track-to-something band picker)."""

from __future__ import annotations

import math
from typing import Callable, Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QCheckBox, QGridLayout, QLabel, QSlider, QVBoxLayout, QWidget

from ..theme import SPACE_SM, SPACE_XS

_STEPS = 1000


def _default_format(value: float) -> str:
    return f"{value:.3g}"


class LogRangeSelector(QWidget):
    """Two log-scale sliders (Min / Max) and a checkbox that enables the range.

    The range always satisfies ``low * min_ratio <= high``: dragging one
    slider past the other is clamped. `get_range()` is None while disabled.
    `on_change(range_or_None)` is called and `range_changed(object)` emitted
    when the range changes while enabled, and when the checkbox toggles.
    """

    range_changed = pyqtSignal(object)

    def __init__(
        self,
        min_value: float,
        max_value: float,
        min_ratio: float = 1.0,
        label: str = "Range",
        format_value: Callable[[float], str] = _default_format,
        enabled: bool = False,
        on_change: Optional[Callable[[Optional[tuple[float, float]]], None]] = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        if min_value <= 0 or max_value <= min_value:
            raise ValueError("need 0 < min_value < max_value for a log scale")
        if min_ratio < 1.0 or min_value * min_ratio > max_value:
            raise ValueError("min_ratio must be >= 1 and fit between min_value and max_value")
        self.min_value = float(min_value)
        self.max_value = float(max_value)
        self.min_ratio = float(min_ratio)
        self.format_value = format_value
        self.on_change = on_change
        self._low = self.min_value
        self._high = self.max_value

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(SPACE_XS)

        self.checkbox = QCheckBox(label)
        self.checkbox.setChecked(enabled)
        self.checkbox.toggled.connect(lambda _on: self._notify())
        layout.addWidget(self.checkbox)

        grid = QGridLayout()
        grid.setContentsMargins(SPACE_SM, 0, 0, 0)
        grid.setHorizontalSpacing(SPACE_SM)
        grid.setColumnStretch(1, 1)
        self.min_slider, self.min_label = self._slider_row(grid, 0, "Min:", self._on_min_moved)
        self.max_slider, self.max_label = self._slider_row(grid, 1, "Max:", self._on_max_moved)
        layout.addLayout(grid)
        self._sync_widgets()

    def _slider_row(
        self, grid: QGridLayout, row: int, text: str, slot: Callable[[int], None]
    ) -> tuple[QSlider, QLabel]:
        grid.addWidget(QLabel(text), row, 0)
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(0, _STEPS)
        slider.valueChanged.connect(slot)
        grid.addWidget(slider, row, 1)
        value_label = QLabel()
        value_label.setMinimumWidth(value_label.fontMetrics().averageCharWidth() * 9)
        grid.addWidget(value_label, row, 2)
        return slider, value_label

    # Slider position (0..1) <-> value, logarithmic.
    def _to_value(self, position: int) -> float:
        return self.min_value * (self.max_value / self.min_value) ** (position / _STEPS)

    def _to_position(self, value: float) -> int:
        span = math.log(self.max_value / self.min_value)
        return round(math.log(value / self.min_value) / span * _STEPS)

    def _on_min_moved(self, position: int) -> None:
        self._low = self._to_value(position)
        if self._low * self.min_ratio > self._high:
            self._low = self._high / self.min_ratio
        self._changed()

    def _on_max_moved(self, position: int) -> None:
        self._high = self._to_value(position)
        if self._low * self.min_ratio > self._high:
            self._high = min(self._low * self.min_ratio, self.max_value)
        self._changed()

    def _changed(self) -> None:
        self._sync_widgets()
        if self.checkbox.isChecked():
            self._notify()

    def _sync_widgets(self) -> None:
        for slider, value in ((self.min_slider, self._low), (self.max_slider, self._high)):
            slider.blockSignals(True)
            slider.setValue(self._to_position(value))
            slider.blockSignals(False)
        self.min_label.setText(self.format_value(self._low))
        self.max_label.setText(self.format_value(self._high))

    def _notify(self) -> None:
        current = self.get_range()
        if self.on_change:
            self.on_change(current)
        self.range_changed.emit(current)

    # ── Public API ───────────────────────────────────────────────────────
    def get_range(self) -> Optional[tuple[float, float]]:
        """(low, high) when enabled, else None."""
        return self.get_values() if self.checkbox.isChecked() else None

    def get_values(self) -> tuple[float, float]:
        """(low, high) whether enabled or not."""
        return (self._low, self._high)

    def set_range(self, low: float, high: float) -> None:
        """Set the range (clamped to the bounds and min_ratio); notifies when enabled."""
        low = min(max(float(low), self.min_value), self.max_value / self.min_ratio)
        high = min(max(float(high), low * self.min_ratio), self.max_value)
        self._low, self._high = low, high
        self._changed()

    def is_enabled(self) -> bool:
        return self.checkbox.isChecked()

    def set_enabled(self, enabled: bool) -> None:
        """Tick or untick the enable checkbox (notifies on change)."""
        self.checkbox.setChecked(enabled)
