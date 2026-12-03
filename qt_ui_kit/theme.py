"""Shared dark Qt theme: palette, fonts, spacing, `apply_theme` and style helpers.

Same brand as `tk_ui_kit.theme`: #111111 (background), #FFFFFF (text),
#C4142F (accent), plus derived tints and three status colours.
Fonts: Staatliches for titles and accents, DM Sans for regular text.

Variants (the ttk `Accent.TButton`, `Dim.TLabel`... styles) are dynamic
properties matched by the global style sheet:

- buttons: ``set_variant(button, "accent" | "danger" | "success")``
- labels: ``set_role(label, "dim" | "accent" | "mono" | "title" | "success" | "warning" | "danger")``
- frames: ``set_role(frame, "card" | "panel")`` (use a QFrame, plain QWidgets paint no background)
- inputs: ``set_invalid(widget, True)`` draws a danger border
"""

from __future__ import annotations

import atexit
from pathlib import Path
from string import Template
from typing import Callable

from PyQt6.QtCore import QEvent, QObject
from PyQt6.QtGui import QColor, QFont, QPalette
from PyQt6.QtWidgets import (
    QApplication,
    QGroupBox,
    QHeaderView,
    QLabel,
    QPushButton,
    QTabBar,
    QWidget,
)

from .fonts import DISPLAY_FAMILY, TEXT_FAMILY, register_fonts, resolve_family

# ── Palette (identical to tk_ui_kit.theme) ─────────────────────────────────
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

# Shades used by the tk theme inline (danger/success button states, scrollbar).
_DANGER_HOVER_BG = "#2A1216"
_SUCCESS_BORDER = "#24533D"
_SUCCESS_HOVER_BG = "#16281F"
_SCROLL_HANDLE = "#333333"
_SCROLL_HANDLE_HOVER = "#4A4A4A"

# Arrow and check-mark images used by the style sheet.
ICONS_DIR = Path(__file__).resolve().parent / "icons"

# ── Typography: (family, point_size[, "bold"]) like tk_ui_kit ──────────────
MONO_FAMILY = "Consolas"
MONO_FALLBACKS = (MONO_FAMILY, "DejaVu Sans Mono", "Liberation Mono", "Menlo", "monospace")

FONT_TITLE   = (DISPLAY_FAMILY, 20)            # window title
FONT_HEAD    = (DISPLAY_FAMILY, 15)            # section titles
FONT_SUBHEAD = (DISPLAY_FAMILY, 12)            # tabs, group titles, table headings
FONT_UI      = (TEXT_FAMILY, 10)
FONT_UI_SM   = (TEXT_FAMILY, 9)
FONT_BOLD    = (TEXT_FAMILY, 10, "bold")
FONT_MONO    = (MONO_FAMILY, 10)               # paths, timings, technical values
FONT_MONO_SM = (MONO_FAMILY, 9)

FontSpec = tuple  # (family, point_size) or (family, point_size, "bold")

# Real letter spacing for Staatliches (percent of the normal advance).
DISPLAY_LETTER_SPACING = 110.0

# ── Spacing (pixels) ───────────────────────────────────────────────────────
SPACE_XS = 4
SPACE_SM = 8
SPACE_MD = 12
SPACE_LG = 18
SPACE_XL = 24

BUTTON_VARIANTS = ("accent", "danger", "success")
LABEL_ROLES = ("dim", "accent", "mono", "title", "success", "warning", "danger")
FRAME_ROLES = ("card", "panel")

# Label roles that change the font (the others only change the colour).
_ROLE_FONTS: dict[str, FontSpec] = {
    "dim": FONT_UI_SM,
    "accent": FONT_SUBHEAD,
    "mono": FONT_MONO,
    "title": FONT_HEAD,
}


def font(spec: FontSpec) -> QFont:
    """QFont for a FONT_* tuple. Staatliches gets real letter spacing."""
    family, size = spec[0], spec[1]
    qfont = QFont()
    if family == MONO_FAMILY:
        qfont.setFamilies(list(MONO_FALLBACKS))
        qfont.setStyleHint(QFont.StyleHint.TypeWriter)
    else:
        qfont.setFamily(resolve_family(family))
    qfont.setPointSizeF(float(size))
    if "bold" in spec[2:]:
        qfont.setWeight(QFont.Weight.Bold)
    if family == DISPLAY_FAMILY:
        qfont.setLetterSpacing(QFont.SpacingType.PercentageSpacing, DISPLAY_LETTER_SPACING)
    return qfont


# ── Style sheet ────────────────────────────────────────────────────────────
_QSS = Template("""
QWidget {
    background-color: $BG;
    color: $FG;
    selection-background-color: $ACCENT;
    selection-color: $FG_BRIGHT;
}
QWidget:disabled { color: $FG_DISABLED; }
QMainWindow, QDialog { background-color: $BG; }
QFrame[role="card"] { background-color: $BG_CARD; }
QFrame[role="panel"] { background-color: $BG_PANEL; }
QLabel { background-color: transparent; }
QLabel[role="dim"], QLabel[role="mono"] { color: $FG_DIM; }
QLabel[role="accent"] { color: $ACCENT_TEXT; }
QLabel[role="title"] { color: $FG_BRIGHT; }
QLabel[role="success"] { color: $SUCCESS; }
QLabel[role="warning"] { color: $WARNING; }
QLabel[role="danger"] { color: $DANGER; }

/* Buttons */
QPushButton, QToolButton {
    background-color: $BG_INPUT;
    color: $FG;
    border: 1px solid $BORDER;
    border-radius: 0px;
    padding: 7px 14px;
}
QToolButton { padding: 5px 8px; }
QPushButton:hover, QToolButton:hover {
    background-color: $BG_HOVER; color: $FG_BRIGHT; border-color: $FG_DIM;
}
QPushButton:focus, QToolButton:focus { border-color: $ACCENT; }
QPushButton:pressed, QToolButton:pressed { background-color: $BG_CARD; }
QPushButton:checked, QToolButton:checked {
    background-color: $ACCENT_DIM; color: $FG_BRIGHT; border-color: $ACCENT;
}
QPushButton:disabled, QToolButton:disabled {
    background-color: $BG_PANEL; color: $FG_DISABLED; border-color: $BORDER;
}
QPushButton[variant="accent"] {
    background-color: $ACCENT; color: $FG_BRIGHT; border-color: $ACCENT; font-weight: bold;
}
QPushButton[variant="accent"]:hover { background-color: $ACCENT_HOVER; border-color: $ACCENT_HOVER; }
QPushButton[variant="accent"]:pressed, QPushButton[variant="accent"]:checked {
    background-color: $ACCENT_DIM; border-color: $ACCENT_DIM;
}
QPushButton[variant="accent"]:focus { border-color: $FG_BRIGHT; }
QPushButton[variant="accent"]:disabled {
    background-color: $ACCENT_DIM; color: $FG_DIM; border-color: $ACCENT_DIM;
}
QPushButton[variant="danger"] { background-color: $BG; color: $DANGER; border-color: $ACCENT_DIM; }
QPushButton[variant="danger"]:hover {
    background-color: $DANGER_HOVER_BG; color: $FG_BRIGHT; border-color: $ACCENT;
}
QPushButton[variant="danger"]:pressed { background-color: $ACCENT_DIM; }
QPushButton[variant="success"] {
    background-color: $BG; color: $SUCCESS; border-color: $SUCCESS_BORDER; font-weight: bold;
}
QPushButton[variant="success"]:hover { background-color: $SUCCESS_HOVER_BG; color: $FG_BRIGHT; }
QPushButton[variant="success"]:pressed { background-color: $SUCCESS_BORDER; }
QPushButton[variant="danger"]:disabled, QPushButton[variant="success"]:disabled {
    background-color: $BG; color: $FG_DISABLED; border-color: $BORDER;
}

/* MultiSelectCombobox field: looks like an input */
QPushButton#MultiSelectField {
    background-color: $BG_INPUT; color: $FG_BRIGHT; text-align: left; padding: 6px 10px;
}
QPushButton#MultiSelectField[empty="true"] { color: $FG_DIM; }
QPushButton#MultiSelectField:hover { background-color: $BG_HOVER; }

/* Text inputs */
QLineEdit, QPlainTextEdit, QTextEdit, QAbstractSpinBox, QComboBox {
    background-color: $BG_INPUT;
    color: $FG;
    border: 1px solid $BORDER;
    border-radius: 0px;
    selection-background-color: $ACCENT;
    selection-color: $FG_BRIGHT;
}
QLineEdit { padding: 6px 10px; }
QAbstractSpinBox { padding: 5px 8px; }
QComboBox { padding: 5px 8px; }
QPlainTextEdit, QTextEdit { background-color: $BG_CARD; padding: 4px; }
QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus, QAbstractSpinBox:focus, QComboBox:focus {
    border-color: $ACCENT;
}
QLineEdit[readOnly="true"] { background-color: $BG_PANEL; color: $FG_DIM; }
QLineEdit:disabled, QAbstractSpinBox:disabled, QComboBox:disabled,
QPlainTextEdit:disabled, QTextEdit:disabled {
    background-color: $BG_PANEL; color: $FG_DISABLED;
}
QLineEdit[invalid="true"], QPlainTextEdit[invalid="true"], QTextEdit[invalid="true"],
QAbstractSpinBox[invalid="true"], QComboBox[invalid="true"] { border-color: $DANGER; }

QComboBox:hover, QAbstractSpinBox:hover { background-color: $BG_HOVER; }
QComboBox::drop-down {
    subcontrol-origin: padding; subcontrol-position: center right;
    width: 22px; border: none; background: transparent;
}
QComboBox::down-arrow, QAbstractSpinBox::down-arrow {
    image: url($ICONS/arrow-down.svg); width: 10px; height: 6px;
}
QAbstractSpinBox::up-arrow { image: url($ICONS/arrow-up.svg); width: 10px; height: 6px; }
QComboBox::down-arrow:disabled, QAbstractSpinBox::up-arrow:disabled,
QAbstractSpinBox::down-arrow:disabled { image: none; }
QAbstractSpinBox::up-button, QAbstractSpinBox::down-button {
    subcontrol-origin: border; width: 18px; border: none; background: transparent;
}
QAbstractSpinBox::up-button { subcontrol-position: top right; }
QAbstractSpinBox::down-button { subcontrol-position: bottom right; }
QComboBox QAbstractItemView {
    background-color: $BG_INPUT;
    color: $FG;
    border: 1px solid $BORDER;
    outline: 0;
    selection-background-color: $ACCENT;
    selection-color: $FG_BRIGHT;
}
QComboBox QAbstractItemView::item { min-height: 24px; padding: 0px 8px; }

/* Check boxes and radio buttons */
QCheckBox, QRadioButton { background-color: transparent; spacing: 8px; padding: 2px 0px; }
QCheckBox:hover, QRadioButton:hover { color: $FG_BRIGHT; }
QCheckBox::indicator, QRadioButton::indicator {
    width: 14px; height: 14px; background-color: $BG_INPUT; border: 1px solid $BORDER;
}
QRadioButton::indicator { border-radius: 8px; }
QCheckBox::indicator:hover, QRadioButton::indicator:hover {
    background-color: $BG_HOVER; border-color: $FG_DIM;
}
QCheckBox::indicator:checked, QRadioButton::indicator:checked {
    background-color: $ACCENT; border-color: $ACCENT;
}
QCheckBox::indicator:checked { image: url($ICONS/check.svg); }
QCheckBox::indicator:indeterminate { background-color: $ACCENT_DIM; border-color: $ACCENT; }
QCheckBox::indicator:disabled, QRadioButton::indicator:disabled {
    background-color: $BG_PANEL; border-color: $BORDER;
}

/* Slider */
QSlider { background: transparent; }
QSlider::groove:horizontal { height: 4px; background: $BG_HOVER; }
QSlider::groove:vertical { width: 4px; background: $BG_HOVER; }
QSlider::sub-page:horizontal { background: $ACCENT; }
QSlider::add-page:vertical { background: $ACCENT; }
QSlider::handle:horizontal { width: 14px; margin: -6px 0px; background: $FG; }
QSlider::handle:vertical { height: 14px; margin: 0px -6px; background: $FG; }
QSlider::handle:hover, QSlider::handle:pressed { background: $ACCENT; }
QSlider::sub-page:horizontal:disabled, QSlider::add-page:vertical:disabled { background: $BORDER; }
QSlider::handle:disabled { background: $FG_DISABLED; }

/* Progress bar */
QProgressBar {
    background-color: $BG_HOVER; color: $FG; border: none; text-align: center; min-height: 6px;
}
QProgressBar::chunk { background-color: $ACCENT; }

/* Tabs */
QTabWidget::pane { border: none; background-color: $BG; }
QTabWidget::tab-bar { left: ${SPACE_SM}px; }
QTabBar { background: transparent; }
QTabBar::tab {
    background-color: $BG_PANEL;
    color: $FG_DIM;
    padding: 8px 18px;
    margin: 8px 0px 0px 0px;
    border: none;
}
QTabBar::tab:hover { background-color: $BG_HOVER; color: $FG_BRIGHT; }
QTabBar::tab:selected { background-color: $ACCENT; color: $FG_BRIGHT; }
QTabBar::tab:disabled { color: $FG_DISABLED; }
QTabBar::scroller { width: 24px; }

/* Group box (ttk LabelFrame) */
QGroupBox {
    background-color: $BG;
    border: 1px solid $BORDER;
    margin-top: 12px;
    padding: 14px 14px 14px 14px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 10px;
    padding: 0px 4px;
    color: $ACCENT_TEXT;
    background-color: $BG;
}
QGroupBox::indicator { width: 14px; height: 14px; background-color: $BG_INPUT; border: 1px solid $BORDER; }
QGroupBox::indicator:checked { background-color: $ACCENT; border-color: $ACCENT; }

/* Item views */
QAbstractItemView {
    background-color: $BG_CARD;
    alternate-background-color: $BG_PANEL;
    color: $FG;
    border: 1px solid $BORDER;
    gridline-color: $SEPARATOR;
    outline: 0;
    selection-background-color: $ACCENT;
    selection-color: $FG_BRIGHT;
}
QAbstractItemView:focus { border-color: $BORDER; }
QAbstractItemView::item { padding: 0px 6px; }
QAbstractItemView::item:hover { background-color: $BG_HOVER; color: $FG_BRIGHT; }
QAbstractItemView::item:selected { background-color: $ACCENT; color: $FG_BRIGHT; }
QListView::item { min-height: 26px; }
QHeaderView { background-color: $BG_PANEL; border: none; }
QHeaderView::section {
    background-color: $BG_PANEL;
    color: $FG_DIM;
    border: none;
    border-right: 1px solid $BG;
    padding: 8px 10px;
}
QHeaderView::section:hover { background-color: $BG_HOVER; color: $FG_BRIGHT; }
QTableCornerButton::section { background-color: $BG_PANEL; border: none; }

/* Scroll bars */
QScrollBar:vertical { background: $BG; width: 10px; margin: 0px; border: none; }
QScrollBar:horizontal { background: $BG; height: 10px; margin: 0px; border: none; }
QScrollBar::handle { background: $SCROLL_HANDLE; }
QScrollBar::handle:vertical { min-height: 24px; }
QScrollBar::handle:horizontal { min-width: 24px; }
QScrollBar::handle:hover { background: $SCROLL_HANDLE_HOVER; }
QScrollBar::handle:pressed { background: $ACCENT; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0px; height: 0px; border: none; background: none; }
QScrollBar::add-page, QScrollBar::sub-page { background: none; }
QAbstractScrollArea::corner { background: $BG; }
QScrollArea { border: none; }

/* Menus and tooltips */
QMenuBar { background-color: $BG_PANEL; color: $FG; }
QMenuBar::item { background: transparent; padding: 6px 10px; }
QMenuBar::item:selected { background-color: $BG_HOVER; color: $FG_BRIGHT; }
QMenu { background-color: $BG_CARD; color: $FG; border: 1px solid $BORDER; padding: 4px 0px; }
QMenu::item { padding: 6px 24px 6px 18px; background: transparent; }
QMenu::item:selected { background-color: $ACCENT; color: $FG_BRIGHT; }
QMenu::item:disabled { color: $FG_DISABLED; }
QMenu::separator { height: 1px; background: $SEPARATOR; margin: 4px 0px; }
QToolTip { background-color: $BG_CARD; color: $FG; border: 1px solid $BORDER; padding: 4px 6px; }

/* Splitter, status bar, separators */
QSplitter::handle { background-color: $SEPARATOR; }
QSplitter::handle:horizontal { width: 4px; }
QSplitter::handle:vertical { height: 4px; }
QSplitter::handle:hover { background-color: $ACCENT_DIM; }
QStatusBar { background-color: $BG_PANEL; color: $FG_DIM; border-top: 1px solid $BORDER; }
QStatusBar::item { border: none; }
QStatusBar QLabel { background: transparent; color: $FG_DIM; }
QLabel#AppShellTitle { color: $FG_BRIGHT; }
QFrame#AppShellUnderline { background-color: $ACCENT; }
QFrame[frameShape="4"], QFrame[frameShape="5"] { color: $SEPARATOR; background-color: $SEPARATOR; border: none; }
""")


def stylesheet() -> str:
    """The global style sheet applied by `apply_theme`."""
    return _QSS.substitute(
        BG=BG, BG_PANEL=BG_PANEL, BG_CARD=BG_CARD, BG_INPUT=BG_INPUT, BG_HOVER=BG_HOVER,
        BORDER=BORDER, SEPARATOR=SEPARATOR,
        ACCENT=ACCENT, ACCENT_HOVER=ACCENT_HOVER, ACCENT_DIM=ACCENT_DIM, ACCENT_TEXT=ACCENT_TEXT,
        FG_BRIGHT=FG_BRIGHT, FG=FG, FG_DIM=FG_DIM, FG_DISABLED=FG_DISABLED,
        SUCCESS=SUCCESS, WARNING=WARNING, DANGER=DANGER,
        DANGER_HOVER_BG=_DANGER_HOVER_BG, SUCCESS_BORDER=_SUCCESS_BORDER,
        SUCCESS_HOVER_BG=_SUCCESS_HOVER_BG,
        SCROLL_HANDLE=_SCROLL_HANDLE, SCROLL_HANDLE_HOVER=_SCROLL_HANDLE_HOVER,
        SPACE_SM=SPACE_SM,
        ICONS=ICONS_DIR.as_posix(),
    )


def palette() -> QPalette:
    """QPalette matching the theme (used by Fusion for anything QSS leaves out)."""
    pal = QPalette()
    roles = {
        QPalette.ColorRole.Window: BG,
        QPalette.ColorRole.WindowText: FG,
        QPalette.ColorRole.Base: BG_CARD,
        QPalette.ColorRole.AlternateBase: BG_PANEL,
        QPalette.ColorRole.Text: FG,
        QPalette.ColorRole.Button: BG_INPUT,
        QPalette.ColorRole.ButtonText: FG,
        QPalette.ColorRole.BrightText: FG_BRIGHT,
        QPalette.ColorRole.Highlight: ACCENT,
        QPalette.ColorRole.HighlightedText: FG_BRIGHT,
        QPalette.ColorRole.ToolTipBase: BG_CARD,
        QPalette.ColorRole.ToolTipText: FG,
        QPalette.ColorRole.PlaceholderText: FG_DIM,
        QPalette.ColorRole.Link: ACCENT_TEXT,
        QPalette.ColorRole.LinkVisited: ACCENT_DIM,
        QPalette.ColorRole.Light: BG_HOVER,
        QPalette.ColorRole.Midlight: BORDER,
        QPalette.ColorRole.Mid: BORDER,
        QPalette.ColorRole.Dark: BG_PANEL,
        QPalette.ColorRole.Shadow: "#000000",
    }
    for role, colour in roles.items():
        pal.setColor(role, QColor(colour))
    disabled = QPalette.ColorGroup.Disabled
    for role in (
        QPalette.ColorRole.WindowText,
        QPalette.ColorRole.Text,
        QPalette.ColorRole.ButtonText,
    ):
        pal.setColor(disabled, role, QColor(FG_DISABLED))
    pal.setColor(disabled, QPalette.ColorRole.Highlight, QColor(ACCENT_DIM))
    return pal


class _FontPolisher(QObject):
    """Gives tabs, headings, group titles and role labels their kit font.

    Applied when a widget is polished and once more on its first show, since
    some containers (QTabWidget) reset their children's fonts while polishing.
    A font the app sets after the first show is left alone.
    """

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        kind = event.type()
        if kind == QEvent.Type.Polish and isinstance(obj, QWidget):
            _apply_kit_font(obj)
        elif kind == QEvent.Type.Show and isinstance(obj, QWidget) and not obj.property(_SHOWN_PROPERTY):
            obj.setProperty(_SHOWN_PROPERTY, True)
            _apply_kit_font(obj, force=obj.property(_KIT_FONT_PROPERTY) is not None)
        return False


_polisher: _FontPolisher | None = None

# Remembers which kit font a widget got, so a font the app sets afterwards
# (or a role font set by set_role) is not overwritten when the widget is polished.
_KIT_FONT_PROPERTY = "_qt_ui_kit_font"
_SHOWN_PROPERTY = "_qt_ui_kit_shown"


def _apply_kit_font(widget: QWidget, force: bool = False) -> None:
    if isinstance(widget, (QTabBar, QHeaderView, QGroupBox)):
        key, spec = "display", FONT_SUBHEAD
    elif isinstance(widget, QLabel) and widget.property("role") is not None:
        key = str(widget.property("role"))
        spec = _ROLE_FONTS.get(key)
    else:
        return
    if not force and widget.property(_KIT_FONT_PROPERTY) == key:
        return
    widget.setProperty(_KIT_FONT_PROPERTY, key)
    widget.setFont(font(spec) if spec else QFont())


def apply_theme(app: QApplication) -> None:
    """Apply the dark brand theme to the whole application.

    Call once, right after creating the QApplication and before building windows.
    """
    global _polisher
    register_fonts()
    app.setStyle("Fusion")
    app.setPalette(palette())
    app.setFont(font(FONT_UI))
    if _polisher is None:
        _polisher = _FontPolisher(app)
        app.installEventFilter(_polisher)
        # The filter sees every widget, including Qt-internal ones (combo box
        # popups...). Left installed during interpreter shutdown, it makes PyQt
        # wrap objects Qt is already destroying, which segfaults on exit.
        # atexit handlers run last-registered first, so this runs before
        # PyQt's own exit cleanup. (Not aboutToQuit: nested app.exec() loops
        # would remove it while the app keeps running.)
        atexit.register(_remove_polisher)
    app.setStyleSheet(stylesheet())


def _remove_polisher() -> None:
    global _polisher
    app = QApplication.instance()
    if _polisher is not None and app is not None:
        app.removeEventFilter(_polisher)
    _polisher = None


# ── Variant / role helpers ─────────────────────────────────────────────────
def _repolish(widget: QWidget) -> None:
    style = widget.style()
    style.unpolish(widget)
    style.polish(widget)
    widget.update()


def set_variant(widget: QWidget, variant: str | None) -> None:
    """Button variant: "accent", "danger", "success", or None for the default look."""
    if variant is not None and variant not in BUTTON_VARIANTS:
        raise ValueError(f"unknown variant {variant!r}; expected one of {BUTTON_VARIANTS}")
    widget.setProperty("variant", variant)
    _repolish(widget)


def set_role(widget: QWidget, role: str | None) -> None:
    """Label role (LABEL_ROLES) or frame role (FRAME_ROLES); None resets it."""
    if role is not None and role not in LABEL_ROLES + FRAME_ROLES:
        raise ValueError(f"unknown role {role!r}; expected one of {LABEL_ROLES + FRAME_ROLES}")
    widget.setProperty("role", role)
    _repolish(widget)
    if role is None and isinstance(widget, QLabel) and widget.property(_KIT_FONT_PROPERTY):
        widget.setProperty(_KIT_FONT_PROPERTY, None)
        widget.setFont(QFont())
    else:
        _apply_kit_font(widget, force=True)


def set_invalid(widget: QWidget, invalid: bool = True) -> None:
    """Mark an input as invalid (danger border) or valid again."""
    widget.setProperty("invalid", bool(invalid))
    _repolish(widget)


# ── Convenience constructors ───────────────────────────────────────────────
def _button(
    text: str, variant: str, parent: QWidget | None, on_click: Callable[[], None] | None
) -> QPushButton:
    button = QPushButton(text, parent)
    set_variant(button, variant)
    if on_click is not None:
        button.clicked.connect(lambda _checked=False: on_click())
    return button


def accent_button(
    text: str, parent: QWidget | None = None, on_click: Callable[[], None] | None = None
) -> QPushButton:
    """Primary action button (ttk Accent.TButton)."""
    return _button(text, "accent", parent, on_click)


def danger_button(
    text: str, parent: QWidget | None = None, on_click: Callable[[], None] | None = None
) -> QPushButton:
    """Outlined destructive action button (ttk Danger.TButton)."""
    return _button(text, "danger", parent, on_click)


def success_button(
    text: str, parent: QWidget | None = None, on_click: Callable[[], None] | None = None
) -> QPushButton:
    """Outlined confirm button (ttk Success.TButton)."""
    return _button(text, "success", parent, on_click)


def _label(text: str, role: str, parent: QWidget | None) -> QLabel:
    label = QLabel(text, parent)
    set_role(label, role)
    return label


def title_label(text: str, parent: QWidget | None = None) -> QLabel:
    """Section title in Staatliches (ttk Title.TLabel)."""
    return _label(text, "title", parent)


def dim_label(text: str, parent: QWidget | None = None) -> QLabel:
    """Small muted helper text (ttk Dim.TLabel)."""
    return _label(text, "dim", parent)


def mono_label(text: str, parent: QWidget | None = None) -> QLabel:
    """Monospace technical value (ttk Mono.TLabel)."""
    return _label(text, "mono", parent)


def accent_label(text: str, parent: QWidget | None = None) -> QLabel:
    """Accent-coloured Staatliches heading (ttk Accent.TLabel)."""
    return _label(text, "accent", parent)
