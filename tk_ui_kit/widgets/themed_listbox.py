"""tk.Listbox with the theme's colours (ttk has no listbox of its own)."""

from __future__ import annotations

import tkinter as tk

from ..theme import ACCENT, BG_CARD, BORDER, FG, FG_BRIGHT, FG_DISABLED, FONT_UI


class ThemedListbox(tk.Listbox):
    """Drop-in replacement for tk.Listbox, styled like the Treeview.

    Any option passed explicitly overrides the themed default.
    """

    def __init__(self, parent: tk.Misc, **kwargs) -> None:
        options = dict(
            bg=BG_CARD,
            fg=FG,
            disabledforeground=FG_DISABLED,
            selectbackground=ACCENT,
            selectforeground=FG_BRIGHT,
            font=FONT_UI,
            relief="flat",
            borderwidth=0,
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=ACCENT,
            activestyle="none",
        )
        options.update(kwargs)
        super().__init__(parent, **options)
