"""Vertically scrolling page container (tk ScrollableFrame)."""

from __future__ import annotations

from PyQt6.QtCore import QEvent, QObject, Qt
from PyQt6.QtWidgets import (
    QAbstractSpinBox,
    QApplication,
    QComboBox,
    QFrame,
    QScrollArea,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from ..theme import SPACE_LG, SPACE_SM

# Controls that change their value on the mouse wheel. Inside a scrolling page
# they only take the wheel once focused, otherwise the page scrolls.
_WHEEL_GREEDY = (QAbstractSpinBox, QComboBox, QSlider)


class ScrollableFrame(QScrollArea):
    """Scroll area whose content widget (`get_frame()`) has a QVBoxLayout.

    The content gets the theme's page padding and spacing; add widgets with
    `get_layout().addWidget(...)` or give rows their own layouts. The mouse
    wheel scrolls the page anywhere over it, including over unfocused spin
    boxes, combo boxes and sliders.
    """

    def __init__(
        self,
        padding: int = SPACE_LG,
        spacing: int = SPACE_SM,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self._inner = QWidget()
        self._layout = QVBoxLayout(self._inner)
        self._layout.setContentsMargins(padding, padding, padding, padding)
        self._layout.setSpacing(spacing)
        self._layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.setWidget(self._inner)
        self._watch(self._inner)

    def get_frame(self) -> QWidget:
        """The content widget."""
        return self._inner

    def get_layout(self) -> QVBoxLayout:
        """The content widget's layout."""
        return self._layout

    def _watch(self, widget: QWidget) -> None:
        widget.installEventFilter(self)
        if isinstance(widget, _WHEEL_GREEDY):
            widget.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        for child in widget.findChildren(QWidget):
            child.installEventFilter(self)
            if isinstance(child, _WHEEL_GREEDY):
                child.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        kind = event.type()
        if kind == QEvent.Type.ChildAdded:
            child = event.child()
            if isinstance(child, QWidget):
                self._watch(child)
        elif (
            kind == QEvent.Type.Wheel
            and isinstance(obj, _WHEEL_GREEDY)
            and not obj.hasFocus()
        ):
            QApplication.sendEvent(self.verticalScrollBar(), event)
            return True
        return super().eventFilter(obj, event)
