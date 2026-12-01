"""Themed application frame: header, content notebook and status bar."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Callable

from ..theme import (
    ACCENT,
    BG_PANEL,
    BORDER,
    FG_BRIGHT,
    FG_DIM,
    FONT_TITLE,
    FONT_UI_SM,
    SPACE_LG,
    SPACE_SM,
    SPACE_XL,
)

HEADER_HEIGHT = 64
STATUS_HEIGHT = 30


class AppShell:
    """Lays out a root window as header / notebook / status bar.

    The shell takes rows 0-3 of `root`'s grid. Add tabs to `notebook`,
    actions with `add_header_button`, and report progress with `set_status`.
    """

    def __init__(self, root: tk.Misc, title: str, version: str = "", status: str = "Ready.") -> None:
        self.root = root
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)

        # ── Header ───────────────────────────────────────────────────────
        self.header = tk.Frame(root, bg=BG_PANEL, height=HEADER_HEIGHT)
        self.header.grid(row=0, column=0, sticky="ew")
        self.header.pack_propagate(False)

        tk.Label(
            self.header, text=title, bg=BG_PANEL, fg=FG_BRIGHT, font=FONT_TITLE
        ).pack(side=tk.LEFT, padx=(SPACE_XL, 0))

        self._header_actions = tk.Frame(self.header, bg=BG_PANEL)
        self._header_actions.pack(side=tk.RIGHT, padx=(0, SPACE_XL))

        # Accent underline
        tk.Frame(root, bg=ACCENT, height=2).grid(row=0, column=0, sticky="sew")

        # ── Content ──────────────────────────────────────────────────────
        content = ttk.Frame(root)
        content.grid(row=1, column=0, sticky="nsew")
        content.columnconfigure(0, weight=1)
        content.rowconfigure(0, weight=1)

        self.notebook = ttk.Notebook(content)
        self.notebook.grid(row=0, column=0, sticky="nsew")

        # ── Status bar ───────────────────────────────────────────────────
        tk.Frame(root, bg=BORDER, height=1).grid(row=2, column=0, sticky="ew")

        status_bar = tk.Frame(root, bg=BG_PANEL, height=STATUS_HEIGHT)
        status_bar.grid(row=3, column=0, sticky="ew")
        status_bar.pack_propagate(False)

        self.status_var = tk.StringVar(master=root, value=status)
        tk.Label(
            status_bar, textvariable=self.status_var, bg=BG_PANEL, fg=FG_DIM,
            font=FONT_UI_SM, anchor="w",
        ).pack(side=tk.LEFT, padx=SPACE_LG, fill=tk.Y)

        if version:
            tk.Label(
                status_bar, text=version, bg=BG_PANEL, fg=FG_DIM, font=FONT_UI_SM
            ).pack(side=tk.RIGHT, padx=SPACE_LG)

    def add_header_button(
        self, text: str, command: Callable[[], None], style: str = "Accent.TButton"
    ) -> ttk.Button:
        """Add an action button to the right of the header (added right to left)."""
        button = ttk.Button(self._header_actions, text=text, command=command, style=style)
        button.pack(side=tk.RIGHT, padx=(SPACE_SM, 0))
        return button

    def set_status(self, message: str) -> None:
        self.status_var.set(message)
