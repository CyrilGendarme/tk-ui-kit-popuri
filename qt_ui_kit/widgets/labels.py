"""Muted helper text and accent section headers (tk InfoLabel / HeaderLabel)."""

from __future__ import annotations

from PyQt6.QtWidgets import QLabel, QWidget

from ..theme import set_role


class InfoLabel(QLabel):
    """Muted helper text label (role "dim"). Word-wraps when `wraplength` (px) is set."""

    def __init__(self, text: str = "", wraplength: int = 0, parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        set_role(self, "dim")
        if wraplength:
            self.setWordWrap(True)
            self.setMaximumWidth(wraplength)


class HeaderLabel(QLabel):
    """Section header label (role "accent": Staatliches, accent text colour).

    `size` overrides the point size; by default the theme's FONT_SUBHEAD size.
    """

    def __init__(self, text: str = "", size: int | None = None, parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        set_role(self, "accent")
        if size is not None:
            header_font = self.font()
            header_font.setPointSize(size)
            self.setFont(header_font)
