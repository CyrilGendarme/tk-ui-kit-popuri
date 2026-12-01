import tkinter as tk
from tkinter import ttk
from ..theme import BG, SPACE_LG
from .layout import space_grid


class ScrollableFrame(ttk.Frame):
    """A scrollable frame container.

    The content frame gets the theme's page padding. With `auto_spacing`
    (default), grid children laid out without padding, at any depth, get the
    theme's spacing too, including widgets added later.
    """

    def __init__(self, parent, padding=SPACE_LG, auto_spacing: bool = True, **kwargs):
        super().__init__(parent, **kwargs)

        self.canvas = tk.Canvas(self, bg=BG, highlightthickness=0, bd=0)
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self._inner = ttk.Frame(self.canvas, padding=padding)
        self._auto_spacing = auto_spacing
        self._spacing_pending = False
        self._inner_id = self.canvas.create_window((0, 0), window=self._inner, anchor="nw")

        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self._inner.bind("<Configure>", self._on_inner_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)

        # Only scroll when mouse is over THIS canvas — no bind_all
        self.canvas.bind("<Enter>", self._bind_mousewheel)
        self.canvas.bind("<Leave>", self._unbind_mousewheel)
        self._inner.bind("<Enter>", self._bind_mousewheel)
        self._inner.bind("<Leave>", self._unbind_mousewheel)

    def _bind_mousewheel(self, _=None):
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _unbind_mousewheel(self, _=None):
        self.canvas.unbind_all("<MouseWheel>")

    def _on_inner_configure(self, _):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        # Content changed size (built or rebuilt): space new rows once idle.
        if self._auto_spacing and not self._spacing_pending:
            self._spacing_pending = True
            self.after_idle(self._apply_spacing)

    def _apply_spacing(self):
        self._spacing_pending = False
        if self.winfo_exists():
            space_grid(self._inner, recursive=True)

    def _on_canvas_configure(self, e):
        self.canvas.itemconfig(self._inner_id, width=e.width)

    def _on_mousewheel(self, e):
        self.canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")

    def get_frame(self) -> ttk.Frame:
        return self._inner
