"""Shared dark ttk theme: palette, fonts, spacing and `apply_theme`.

Brand colours: #111111 (background), #FFFFFF (text), #C4142F (accent).
Every other colour below is a tint/shade derived from those three, plus
three status colours (success / warning / danger) kept for feedback text.
Fonts: Staatliches for titles and accents, DM Sans for regular text.
"""

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from .fonts import DISPLAY_FAMILY, TEXT_FAMILY, register_bundled_fonts

# Register the bundled TTFs as early as possible (before any font is created).
register_bundled_fonts()


# ── Palette ────────────────────────────────────────────────────────────────
BG           = "#111111"   # brand background
BG_PANEL     = "#161616"   # header, status bar, tab strip, table headings
BG_CARD      = "#1A1A1A"   # tables and raised surfaces
BG_INPUT     = "#202020"   # entries, comboboxes
BG_HOVER     = "#262626"   # hovered controls
BORDER       = "#2E2E2E"
SEPARATOR    = "#242424"

ACCENT       = "#C4142F"   # brand red: primary buttons, selection, focus
ACCENT_HOVER = "#DA1F3B"
ACCENT_DIM   = "#8E0F22"   # pressed state, subtle accent fills
ACCENT_TEXT  = "#EA4A61"   # brand red lightened for small text on BG (4.5:1+)
ACCENT2      = "#FFFFFF"   # kept for compatibility (was the teal secondary)

FG_BRIGHT    = "#FFFFFF"   # brand white: titles, selected items
FG           = "#EDEDED"   # body text, a touch softer than pure white
FG_DIM       = "#9A9A9A"   # secondary / helper text
FG_DISABLED  = "#5C5C5C"

SUCCESS      = "#4CC38A"
WARNING      = "#E8A33D"
DANGER       = "#FF5A6E"

# ── Typography ─────────────────────────────────────────────────────────────
FONT_TITLE   = (DISPLAY_FAMILY, 20)            # window title
FONT_HEAD    = (DISPLAY_FAMILY, 15)            # section titles
FONT_SUBHEAD = (DISPLAY_FAMILY, 12)            # tabs, group labels, table headings
FONT_UI      = (TEXT_FAMILY, 10)
FONT_UI_SM   = (TEXT_FAMILY, 9)
FONT_BOLD    = (TEXT_FAMILY, 10, "bold")
FONT_MONO    = ("Consolas", 10)                # paths, timings, technical values
FONT_MONO_SM = ("Consolas", 9)

# Tk has no letter-spacing option: Staatliches text is "tracked" by putting a
# hair space between characters (see `track`). apply_theme does it automatically
# for tabs, labelframe titles, Accent/Title labels and tk.Labels in Staatliches.
TRACKING_CHAR = "\u200a"  # HAIR SPACE, about 1/10 em

# ── Spacing (pixels) ───────────────────────────────────────────────────────
# Use these for padx/pady so every screen breathes the same way.
SPACE_XS = 4
SPACE_SM = 8
SPACE_MD = 12
SPACE_LG = 18
SPACE_XL = 24


def apply_theme(root: tk.Tk) -> None:
    """Apply the dark brand theme to the entire app."""
    root.configure(bg=BG)
    _set_default_fonts(root)
    _install_tracking(root)

    style = ttk.Style(root)
    style.theme_use("clam")

    # ── General ──────────────────────────────────────────────────────────
    style.configure(".",
        background=BG,
        foreground=FG,
        fieldbackground=BG_INPUT,
        bordercolor=BORDER,
        darkcolor=BG,
        lightcolor=BG,
        troughcolor=BG_PANEL,
        selectbackground=ACCENT,
        selectforeground=FG_BRIGHT,
        insertcolor=FG_BRIGHT,
        font=FONT_UI,
        relief="flat",
        borderwidth=0,
        focuscolor=ACCENT,
    )
    style.map(".", foreground=[("disabled", FG_DISABLED)])

    # ── Frames ────────────────────────────────────────────────────────────
    style.configure("TFrame", background=BG)
    style.configure("Card.TFrame", background=BG_CARD)
    style.configure("Panel.TFrame", background=BG_PANEL)

    # ── LabelFrame: outlined group on the page background ────────────────
    # Same background as the page so plain labels inside never show patches.
    style.configure("TLabelframe",
        background=BG,
        bordercolor=BORDER,
        lightcolor=BORDER,
        darkcolor=BORDER,
        relief="solid",
        borderwidth=1,
        padding=(SPACE_MD + 2, SPACE_SM, SPACE_MD + 2, SPACE_MD + 2),
    )
    style.configure("TLabelframe.Label",
        background=BG,
        foreground=ACCENT_TEXT,
        font=FONT_SUBHEAD,
        padding=(SPACE_XS, 0),
    )

    # ── Labels ────────────────────────────────────────────────────────────
    style.configure("TLabel", background=BG, foreground=FG, font=FONT_UI)
    style.configure("Dim.TLabel", background=BG, foreground=FG_DIM, font=FONT_UI_SM)
    style.configure("Accent.TLabel", background=BG, foreground=ACCENT_TEXT, font=FONT_SUBHEAD)
    style.configure("Mono.TLabel", background=BG, foreground=FG_DIM, font=FONT_MONO)
    style.configure("Title.TLabel", background=BG, foreground=FG_BRIGHT, font=FONT_HEAD)
    style.configure("Success.TLabel", background=BG, foreground=SUCCESS, font=FONT_UI)
    style.configure("Warning.TLabel", background=BG, foreground=WARNING, font=FONT_UI)
    style.configure("Danger.TLabel", background=BG, foreground=DANGER, font=FONT_UI)

    # ── Buttons ───────────────────────────────────────────────────────────
    button_padding = (SPACE_MD + 2, SPACE_SM - 1)

    style.configure("TButton",
        background=BG_INPUT,
        foreground=FG,
        font=FONT_UI,
        borderwidth=1,
        bordercolor=BORDER,
        lightcolor=BG_INPUT,
        darkcolor=BG_INPUT,
        relief="flat",
        padding=button_padding,
        anchor="center",
    )
    style.map("TButton",
        background=[("disabled", BG_PANEL), ("pressed", BG_CARD), ("active", BG_HOVER)],
        foreground=[("disabled", FG_DISABLED), ("active", FG_BRIGHT)],
        bordercolor=[("focus", ACCENT), ("active", FG_DIM)],
        lightcolor=[("active", BG_HOVER)],
        darkcolor=[("active", BG_HOVER)],
    )

    style.configure("Accent.TButton",
        background=ACCENT,
        foreground=FG_BRIGHT,
        font=FONT_BOLD,
        bordercolor=ACCENT,
        lightcolor=ACCENT,
        darkcolor=ACCENT,
        padding=button_padding,
    )
    style.map("Accent.TButton",
        background=[("disabled", ACCENT_DIM), ("pressed", ACCENT_DIM), ("active", ACCENT_HOVER)],
        foreground=[("disabled", FG_DIM), ("active", FG_BRIGHT)],
        bordercolor=[("active", ACCENT_HOVER)],
        lightcolor=[("active", ACCENT_HOVER)],
        darkcolor=[("active", ACCENT_HOVER)],
    )

    # Destructive action: outlined, so it never competes with the primary button.
    style.configure("Danger.TButton",
        background=BG,
        foreground=DANGER,
        font=FONT_UI,
        borderwidth=1,
        bordercolor=ACCENT_DIM,
        lightcolor=BG,
        darkcolor=BG,
        padding=button_padding,
    )
    style.map("Danger.TButton",
        background=[("pressed", ACCENT_DIM), ("active", "#2A1216")],
        foreground=[("active", FG_BRIGHT)],
        bordercolor=[("active", ACCENT)],
    )

    style.configure("Success.TButton",
        background=BG,
        foreground=SUCCESS,
        font=FONT_BOLD,
        borderwidth=1,
        bordercolor="#24533D",
        lightcolor=BG,
        darkcolor=BG,
        padding=button_padding,
    )
    style.map("Success.TButton",
        background=[("pressed", "#24533D"), ("active", "#16281F")],
        foreground=[("active", FG_BRIGHT)],
    )

    # ── Notebook (tabs) ───────────────────────────────────────────────────
    style.configure("TNotebook",
        background=BG,
        borderwidth=0,
        tabmargins=(SPACE_SM, SPACE_SM, SPACE_SM, 0),
    )
    style.configure("TNotebook.Tab",
        background=BG_PANEL,
        foreground=FG_DIM,
        font=FONT_SUBHEAD,
        padding=(SPACE_LG, SPACE_SM),
        borderwidth=0,
        lightcolor=BG_PANEL,
        bordercolor=BG,
    )
    style.map("TNotebook.Tab",
        background=[("selected", ACCENT), ("active", BG_HOVER)],
        foreground=[("selected", FG_BRIGHT), ("active", FG_BRIGHT)],
        lightcolor=[("selected", ACCENT)],
        expand=[("selected", (0, 0, 0, 0))],
    )

    # ── Entry ─────────────────────────────────────────────────────────────
    style.configure("TEntry",
        fieldbackground=BG_INPUT,
        foreground=FG,
        insertcolor=FG_BRIGHT,
        bordercolor=BORDER,
        lightcolor=BG_INPUT,
        darkcolor=BG_INPUT,
        padding=(SPACE_SM + 2, SPACE_SM - 2),
        font=FONT_UI,
    )
    style.map("TEntry",
        bordercolor=[("focus", ACCENT)],
        lightcolor=[("focus", ACCENT)],
        foreground=[("readonly", FG_DIM), ("disabled", FG_DISABLED)],
        fieldbackground=[("readonly", BG_PANEL)],
    )

    # ── Combobox ──────────────────────────────────────────────────────────
    style.configure("TCombobox",
        fieldbackground=BG_INPUT,
        background=BG_INPUT,
        foreground=FG,
        arrowcolor=FG_DIM,
        bordercolor=BORDER,
        lightcolor=BG_INPUT,
        darkcolor=BG_INPUT,
        padding=(SPACE_SM, SPACE_SM - 2),
        arrowsize=14,
        font=FONT_UI,
    )
    style.map("TCombobox",
        fieldbackground=[("readonly", BG_INPUT)],
        foreground=[("readonly", FG)],
        bordercolor=[("focus", ACCENT)],
        lightcolor=[("focus", ACCENT)],
        arrowcolor=[("active", FG_BRIGHT)],
        background=[("active", BG_HOVER)],
    )
    root.option_add("*TCombobox*Listbox.background", BG_INPUT)
    root.option_add("*TCombobox*Listbox.foreground", FG)
    root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
    root.option_add("*TCombobox*Listbox.selectForeground", FG_BRIGHT)
    root.option_add("*TCombobox*Listbox.font", FONT_UI)
    root.option_add("*TCombobox*Listbox.borderWidth", 0)

    # ── Treeview (tables) ─────────────────────────────────────────────────
    style.configure("Treeview",
        background=BG_CARD,
        foreground=FG,
        fieldbackground=BG_CARD,
        rowheight=_row_height(root),
        borderwidth=0,
        font=FONT_UI,
    )
    style.configure("Treeview.Heading",
        background=BG_PANEL,
        foreground=FG_DIM,
        font=FONT_SUBHEAD,
        relief="flat",
        borderwidth=0,
        lightcolor=BG_PANEL,
        darkcolor=BG_PANEL,
        padding=(SPACE_SM + 2, SPACE_SM),
    )
    style.map("Treeview",
        background=[("selected", ACCENT)],
        foreground=[("selected", FG_BRIGHT)],
    )
    style.map("Treeview.Heading",
        background=[("active", BG_HOVER)],
        foreground=[("active", FG_BRIGHT)],
    )

    # ── Scrollbar ─────────────────────────────────────────────────────────
    style.configure("TScrollbar",
        background="#333333",
        troughcolor=BG,
        bordercolor=BG,
        lightcolor="#333333",
        darkcolor="#333333",
        arrowcolor=FG_DIM,
        relief="flat",
        width=10,
        arrowsize=10,
    )
    style.map("TScrollbar",
        background=[("pressed", ACCENT), ("active", "#4A4A4A")],
        lightcolor=[("pressed", ACCENT), ("active", "#4A4A4A")],
        darkcolor=[("pressed", ACCENT), ("active", "#4A4A4A")],
        arrowcolor=[("active", FG_BRIGHT)],
    )

    # ── Scale / Slider ────────────────────────────────────────────────────
    style.configure("TScale",
        background=FG,
        troughcolor=BG_HOVER,
        bordercolor=BG,
        lightcolor=FG,
        darkcolor=FG,
        sliderrelief="flat",
        sliderlength=14,
        borderwidth=0,
    )
    style.map("TScale",
        background=[("active", ACCENT)],
        lightcolor=[("active", ACCENT)],
        darkcolor=[("active", ACCENT)],
    )

    # ── Checkbutton / Radiobutton ─────────────────────────────────────────
    for widget in ("TCheckbutton", "TRadiobutton"):
        style.configure(widget,
            background=BG,
            foreground=FG,
            indicatorbackground=BG_INPUT,
            indicatorforeground=FG_BRIGHT,
            indicatorcolor=BG_INPUT,
            indicatorrelief="flat",
            indicatormargin=(0, 0, SPACE_SM, 0),
            upperbordercolor=BORDER,
            lowerbordercolor=BORDER,
            padding=(0, 2),
            font=FONT_UI,
        )
        style.map(widget,
            background=[("active", BG)],
            indicatorcolor=[("selected", ACCENT), ("active", BG_HOVER)],
            indicatorbackground=[("selected", ACCENT)],
            foreground=[("disabled", FG_DISABLED), ("active", FG_BRIGHT)],
        )

    # ── Separator ─────────────────────────────────────────────────────────
    style.configure("TSeparator", background=SEPARATOR)

    # ── Progressbar ───────────────────────────────────────────────────────
    style.configure("TProgressbar",
        background=ACCENT,
        troughcolor=BG_HOVER,
        bordercolor=BG,
        lightcolor=ACCENT,
        darkcolor=ACCENT,
        borderwidth=0,
        thickness=6,
    )

    # ── Spinbox ───────────────────────────────────────────────────────────
    style.configure("TSpinbox",
        fieldbackground=BG_INPUT,
        foreground=FG,
        background=BG_INPUT,
        arrowcolor=FG_DIM,
        bordercolor=BORDER,
        lightcolor=BG_INPUT,
        darkcolor=BG_INPUT,
        padding=(SPACE_SM, SPACE_SM - 2),
        font=FONT_UI,
    )
    style.map("TSpinbox",
        bordercolor=[("focus", ACCENT)],
        arrowcolor=[("active", FG_BRIGHT)],
    )


def track(text: str) -> str:
    """Letter-space `text` for Staatliches. Idempotent."""
    if not text or TRACKING_CHAR in text:
        return text
    return TRACKING_CHAR.join(text)


_TRACKED_LABEL_STYLES = {"Accent.TLabel", "Title.TLabel"}


def _uses_display_font(widget: tk.Misc) -> bool:
    try:
        return DISPLAY_FAMILY in str(widget.cget("font"))
    except tk.TclError:
        return False


def apply_tracking(widget: tk.Misc) -> None:
    """Letter-space the Staatliches text of `widget` (not its children)."""
    try:
        cls = widget.winfo_class()
        if cls == "TNotebook":
            for tab_id in widget.tabs():
                widget.tab(tab_id, text=track(widget.tab(tab_id, "text")))
        elif cls == "TLabelframe":
            widget.configure(text=track(widget.cget("text")))
        elif cls == "TLabel":
            if str(widget.cget("style")) in _TRACKED_LABEL_STYLES and not str(widget.cget("textvariable")):
                widget.configure(text=track(widget.cget("text")))
        elif cls == "Label":
            if _uses_display_font(widget) and not str(widget.cget("textvariable")):
                widget.configure(text=track(widget.cget("text")))
    except tk.TclError:
        pass


def _install_tracking(root: tk.Tk) -> None:
    """Track Staatliches text whenever a widget is shown, including ones built later."""
    handler = lambda event: apply_tracking(event.widget)
    for cls in ("TNotebook", "TLabelframe", "TLabel", "Label"):
        root.bind_class(cls, "<Map>", handler, add="+")
    root.bind_class("TNotebook", "<<NotebookTabChanged>>", handler, add="+")


def _set_default_fonts(root: tk.Tk) -> None:
    """Make classic tk widgets, dialogs and menus use DM Sans too."""
    for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkTooltipFont", "TkCaptionFont"):
        try:
            tkfont.nametofont(name, root=root).configure(family=TEXT_FAMILY, size=FONT_UI[1])
        except tk.TclError:
            continue
    try:
        tkfont.nametofont("TkHeadingFont", root=root).configure(
            family=DISPLAY_FAMILY, size=FONT_SUBHEAD[1]
        )
    except tk.TclError:
        pass
    root.option_add("*Font", FONT_UI)


def _row_height(root: tk.Tk) -> int:
    """Row height from the real font metrics so text never looks cramped."""
    try:
        line = tkfont.Font(root=root, font=FONT_UI).metrics("linespace")
    except tk.TclError:
        line = 16
    return max(30, int(line * 1.9))


def fonts_available(root: tk.Tk) -> bool:
    """True when both theme fonts are usable (else Tk silently falls back)."""
    families = set(tkfont.families(root))
    return DISPLAY_FAMILY in families and TEXT_FAMILY in families
