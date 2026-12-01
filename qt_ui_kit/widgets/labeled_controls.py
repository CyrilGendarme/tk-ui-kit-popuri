"""Label + control rows (your-sets LabeledEntry / LabeledSpinbox / LabeledScale)."""

from __future__ import annotations

from typing import Callable, Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QDoubleSpinBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QSlider,
    QSpinBox,
    QWidget,
)

from ..theme import SPACE_SM


def _row(widget: QWidget) -> QHBoxLayout:
    layout = QHBoxLayout(widget)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(SPACE_SM)
    return layout


def _chars(widget: QWidget, count: int) -> int:
    return widget.fontMetrics().averageCharWidth() * count


class LabeledEntry(QWidget):
    """Label then a growing QLineEdit (`entry`). Signal: `text_changed(str)`."""

    text_changed = pyqtSignal(str)

    def __init__(self, label_text: str, width: int = 20, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = _row(self)
        self.label = QLabel(label_text)
        self.entry = QLineEdit()
        self.entry.setMinimumWidth(_chars(self.entry, width))
        self.entry.textChanged.connect(self.text_changed)
        layout.addWidget(self.label)
        layout.addWidget(self.entry, 1)

    def get(self) -> str:
        return self.entry.text()

    def set(self, value: str) -> None:
        self.entry.setText(value)


class LabeledSpinbox(QWidget):
    """Label then a spin box (`spinbox`): QSpinBox, or QDoubleSpinBox when `decimals` > 0.

    `get()` returns a number (the tk version returned the text).
    Signal: `value_changed(float)`.
    """

    value_changed = pyqtSignal(float)

    def __init__(
        self,
        label_text: str,
        from_: float = 0,
        to: float = 100,
        width: int = 10,
        step: float = 1,
        decimals: int = 0,
        value: Optional[float] = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        layout = _row(self)
        self.label = QLabel(label_text)
        self.spinbox: QSpinBox | QDoubleSpinBox
        if decimals > 0:
            self.spinbox = QDoubleSpinBox()
            self.spinbox.setDecimals(decimals)
            self.spinbox.setRange(float(from_), float(to))
            self.spinbox.setSingleStep(float(step))
        else:
            self.spinbox = QSpinBox()
            self.spinbox.setRange(int(from_), int(to))
            self.spinbox.setSingleStep(max(1, int(step)))
        self.spinbox.setMinimumWidth(_chars(self.spinbox, width) + 24)
        if value is not None:
            self.set(value)
        self.spinbox.valueChanged.connect(lambda v: self.value_changed.emit(float(v)))
        layout.addWidget(self.label)
        layout.addWidget(self.spinbox)
        layout.addStretch(1)

    def get(self) -> int | float:
        return self.spinbox.value()

    def set(self, value: float) -> None:
        if isinstance(self.spinbox, QSpinBox):
            self.spinbox.setValue(int(round(value)))
        else:
            self.spinbox.setValue(float(value))


class LabeledSlider(QWidget):
    """Optional label, live value label, then a float slider (your-sets LabeledScale).

    `command(value)` is called and `value_changed(float)` emitted on every move.
    `steps` is the slider resolution between `from_` and `to`.
    """

    value_changed = pyqtSignal(float)

    def __init__(
        self,
        label_text: str = "",
        from_: float = 0.0,
        to: float = 1.0,
        value: Optional[float] = None,
        command: Optional[Callable[[float], None]] = None,
        label_width: int = 6,
        decimals: int = 2,
        steps: int = 1000,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        if to <= from_:
            raise ValueError("`to` must be greater than `from_`")
        self._from = float(from_)
        self._to = float(to)
        self._decimals = decimals
        self._command = command

        layout = _row(self)
        self.label: QLabel | None = None
        if label_text:
            self.label = QLabel(label_text)
            layout.addWidget(self.label)

        self.value_label = QLabel()
        self.value_label.setMinimumWidth(_chars(self.value_label, label_width))
        layout.addWidget(self.value_label)

        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, steps)
        layout.addWidget(self.slider, 1)

        self._value = self._from
        self.set(self._from if value is None else value)
        self.slider.valueChanged.connect(self._on_slider)

    def _on_slider(self, position: int) -> None:
        self._value = self._from + (self._to - self._from) * position / self.slider.maximum()
        self._show()
        if self._command:
            self._command(self._value)
        self.value_changed.emit(self._value)

    def _show(self) -> None:
        self.value_label.setText(f"{self._value:.{self._decimals}f}")

    def get(self) -> float:
        return self._value

    def set(self, value: float) -> None:
        """Set the value without calling `command` or emitting."""
        self._value = min(max(float(value), self._from), self._to)
        position = round((self._value - self._from) / (self._to - self._from) * self.slider.maximum())
        self.slider.blockSignals(True)
        self.slider.setValue(int(position))
        self.slider.blockSignals(False)
        self._show()
