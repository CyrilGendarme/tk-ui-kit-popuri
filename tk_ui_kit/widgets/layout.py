"""Layout helpers that apply the theme's spacing scale."""

from __future__ import annotations

import tkinter as tk

from ..theme import SPACE_MD, SPACE_XS


def space_grid(
    container: tk.Misc,
    padx: int | tuple[int, int] = (0, SPACE_MD),
    pady: int | tuple[int, int] = SPACE_XS,
    recursive: bool = False,
) -> None:
    """Give every grid child of `container` that has no padding yet some room.

    Children laid out with explicit padx/pady keep theirs, so this can be
    called once after building a form instead of padding every `.grid()` call.
    With `recursive`, nested containers are spaced the same way.
    """
    for child in container.grid_slaves():
        info = child.grid_info()
        updates = {}
        if str(info.get("padx", 0)) in ("0", "0 0"):
            updates["padx"] = padx
        if str(info.get("pady", 0)) in ("0", "0 0"):
            updates["pady"] = pady
        if updates:
            child.grid_configure(**updates)
    if recursive:
        for child in container.winfo_children():
            space_grid(child, padx=padx, pady=pady, recursive=True)
