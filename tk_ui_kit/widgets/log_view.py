"""Read-only, themed log panel: a tk.Text with a ttk scrollbar."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ..theme import (
    ACCENT,
    BG_CARD,
    BORDER,
    FG,
    FG_BRIGHT,
    FONT_MONO_SM,
    SPACE_SM,
)


class LogView(ttk.Frame):
    """Scrolling, read-only text log styled like the rest of the theme.

    `append(message)` adds a line and scrolls to it; `clear()` empties it.
    The underlying tk.Text is exposed as `text` for anything else.
    Keyword arguments other than the ones below go to the tk.Text.
    """

    def __init__(
        self,
        parent: tk.Misc,
        height: int = 12,
        wrap: str = "none",
        font=FONT_MONO_SM,
        **text_kwargs,
    ) -> None:
        super().__init__(parent)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        options = dict(
            height=height,
            wrap=wrap,
            font=font,
            bg=BG_CARD,
            fg=FG,
            insertbackground=FG_BRIGHT,
            selectbackground=ACCENT,
            selectforeground=FG_BRIGHT,
            relief="flat",
            borderwidth=0,
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=BORDER,
            padx=SPACE_SM,
            pady=SPACE_SM,
        )
        options.update(text_kwargs)

        self.text = tk.Text(self, **options)
        self.text.grid(row=0, column=0, sticky="nsew")
        self.text.configure(state="disabled")

        scrollbar = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.text.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.text.configure(yscrollcommand=scrollbar.set)

    def append(self, message: str) -> None:
        """Add `message` as a new line and scroll to the end."""
        self.text.configure(state="normal")
        self.text.insert(tk.END, message + "\n")
        self.text.see(tk.END)
        self.text.configure(state="disabled")

    def clear(self) -> None:
        self.text.configure(state="normal")
        self.text.delete("1.0", tk.END)
        self.text.configure(state="disabled")
