"""Layout helpers that apply the theme's spacing scale."""

from __future__ import annotations

from typing import Iterable

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QBoxLayout, QFormLayout, QHBoxLayout, QLabel, QLayout, QVBoxLayout, QWidget

from ..theme import SPACE_MD, SPACE_SM

Margins = int | tuple[int, int, int, int]
LayoutItem = QWidget | QLayout | int | None


def _fill(layout: QBoxLayout, items: Iterable[LayoutItem], spacing: int, margins: Margins) -> None:
    layout.setSpacing(spacing)
    if isinstance(margins, int):
        layout.setContentsMargins(margins, margins, margins, margins)
    else:
        layout.setContentsMargins(*margins)
    for item in items:
        if item is None:
            layout.addStretch(1)
        elif isinstance(item, int):
            layout.addSpacing(item)
        elif isinstance(item, QLayout):
            layout.addLayout(item)
        else:
            layout.addWidget(item)


def vbox(
    *items: LayoutItem,
    spacing: int = SPACE_SM,
    margins: Margins = 0,
    parent: QWidget | None = None,
) -> QVBoxLayout:
    """Vertical layout with kit spacing.

    Items: a QWidget or QLayout is added, an int adds that much fixed space,
    None adds a stretch. With `parent`, the layout is installed on it.
    """
    layout = QVBoxLayout(parent) if parent is not None else QVBoxLayout()
    _fill(layout, items, spacing, margins)
    return layout


def hbox(
    *items: LayoutItem,
    spacing: int = SPACE_SM,
    margins: Margins = 0,
    parent: QWidget | None = None,
) -> QHBoxLayout:
    """Horizontal layout with kit spacing (same item rules as `vbox`)."""
    layout = QHBoxLayout(parent) if parent is not None else QHBoxLayout()
    _fill(layout, items, spacing, margins)
    return layout


def form_layout(
    rows: Iterable[tuple[str | QWidget, QWidget | QLayout]] = (),
    parent: QWidget | None = None,
) -> QFormLayout:
    """Label / field form with kit spacing, labels left-aligned, fields growing.

    `rows` is an optional list of (label, field) pairs added with addRow.
    """
    form = QFormLayout(parent) if parent is not None else QFormLayout()
    form.setContentsMargins(0, 0, 0, 0)
    form.setHorizontalSpacing(SPACE_MD)
    form.setVerticalSpacing(SPACE_SM)
    form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
    form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
    form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.DontWrapRows)
    for label, field in rows:
        add_form_row(form, label, field)
    return form


def add_form_row(form: QFormLayout, label: str | QWidget, field: QWidget | QLayout) -> None:
    """addRow with the label vertically centred on the field (Qt top-aligns it)."""
    if isinstance(label, str):
        label = QLabel(label)
    label.setMinimumHeight(field.sizeHint().height())
    if isinstance(label, QLabel):
        label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
    form.addRow(label, field)
