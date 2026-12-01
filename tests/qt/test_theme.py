"""Theme parity with tk_ui_kit, fonts and style helpers."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QGroupBox, QLabel, QPushButton, QTabWidget, QTableView

from qt_ui_kit import fonts, theme
from qt_ui_kit.theme import (
    accent_button,
    accent_label,
    danger_button,
    dim_label,
    font,
    mono_label,
    set_invalid,
    set_role,
    set_variant,
    success_button,
    title_label,
)

from .conftest import REPO_ROOT, wait_until

PALETTE = (
    "BG", "BG_PANEL", "BG_CARD", "BG_INPUT", "BG_HOVER", "BORDER", "SEPARATOR",
    "ACCENT", "ACCENT_HOVER", "ACCENT_DIM", "ACCENT_TEXT", "ACCENT2",
    "FG_BRIGHT", "FG", "FG_DIM", "FG_DISABLED", "SUCCESS", "WARNING", "DANGER",
)
SPACING = ("SPACE_XS", "SPACE_SM", "SPACE_MD", "SPACE_LG", "SPACE_XL")
FONTS = ("FONT_TITLE", "FONT_HEAD", "FONT_SUBHEAD", "FONT_UI", "FONT_UI_SM", "FONT_BOLD", "FONT_MONO", "FONT_MONO_SM")


def _tk_theme_constants() -> dict[str, object]:
    """Module-level constants of tk_ui_kit/theme.py, read without importing tkinter."""
    tree = ast.parse(Path(REPO_ROOT, "tk_ui_kit", "theme.py").read_text(encoding="utf-8"))
    names = {"DISPLAY_FAMILY": "Staatliches", "TEXT_FAMILY": "DM Sans"}
    constants: dict[str, object] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            value = node.value
            if isinstance(value, ast.Constant):
                constants[node.targets[0].id] = value.value
            elif isinstance(value, ast.Tuple):
                constants[node.targets[0].id] = tuple(
                    names[e.id] if isinstance(e, ast.Name) else e.value for e in value.elts
                )
    return constants


def test_palette_matches_tk_kit():
    tk = _tk_theme_constants()
    for name in PALETTE + SPACING:
        assert getattr(theme, name) == tk[name], name


def test_font_specs_match_tk_kit():
    tk = _tk_theme_constants()
    for name in FONTS:
        assert getattr(theme, name) == tk[name], name


def test_apply_theme_and_fonts(app):
    assert fonts.register_fonts() is True
    assert fonts.register_fonts() is True  # idempotent
    assert fonts.fonts_available()
    assert app.font().family() == fonts.resolve_family(fonts.TEXT_FAMILY)
    assert app.font().pointSize() == 10
    assert app.palette().highlight().color().name().upper() == theme.ACCENT
    assert "QGroupBox" in app.styleSheet()


def test_font_spec_conversion(app):
    display = font(theme.FONT_SUBHEAD)
    assert display.family() == "Staatliches"
    assert display.letterSpacingType() == QFont.SpacingType.PercentageSpacing
    assert display.letterSpacing() > 100
    assert font(theme.FONT_BOLD).weight() == QFont.Weight.Bold
    assert font(theme.FONT_MONO).styleHint() == QFont.StyleHint.TypeWriter


def test_display_font_on_tabs_headings_groups(app):
    tabs = QTabWidget()
    group = QGroupBox("Group")
    inner = QLabel("inner text", group)
    table = QTableView()
    tabs.addTab(group, "Tab")
    tabs.addTab(table, "Table")
    tabs.show()
    assert wait_until(app, lambda: tabs.tabBar().font().family() == "Staatliches")
    assert group.font().family() == "Staatliches"
    assert table.horizontalHeader().font().family() == "Staatliches"
    assert tabs.tabBar().font().letterSpacing() > 100
    # Children of a group box keep the text font.
    assert inner.font().family() == "DM Sans"
    tabs.close()


def test_role_labels_get_fonts(app):
    title = title_label("Title")
    assert title.property("role") == "title"
    assert title.font().family() == "Staatliches"
    assert title.font().pointSize() == theme.FONT_HEAD[1]
    assert accent_label("x").font().pointSize() == theme.FONT_SUBHEAD[1]
    assert dim_label("x").font().pointSize() == theme.FONT_UI_SM[1]
    assert mono_label("x").font().styleHint() == QFont.StyleHint.TypeWriter
    # A role set as a plain dynamic property before showing is applied on polish.
    label = QLabel("raw")
    label.setProperty("role", "title")
    label.show()
    assert wait_until(app, lambda: label.font().family() == "Staatliches")
    set_role(label, None)
    assert label.font().family() == "DM Sans"
    label.close()


def test_variants_and_helpers(app):
    assert accent_button("a").property("variant") == "accent"
    assert danger_button("d").property("variant") == "danger"
    assert success_button("s").property("variant") == "success"
    clicked = []
    button = accent_button("go", on_click=lambda: clicked.append(1))
    button.click()
    assert clicked == [1]
    plain = QPushButton("p")
    set_variant(plain, "danger")
    assert plain.property("variant") == "danger"
    set_variant(plain, None)
    assert plain.property("variant") is None
    with pytest.raises(ValueError):
        set_variant(plain, "primary")
    with pytest.raises(ValueError):
        set_role(QLabel(), "huge")
    set_invalid(plain)
    assert plain.property("invalid") is True
    set_invalid(plain, False)
    assert plain.property("invalid") is False


def test_stylesheet_icons_exist():
    for name in ("arrow-down.svg", "arrow-up.svg", "check.svg"):
        assert (theme.ICONS_DIR / name).is_file()
    assert theme.ICONS_DIR.as_posix() in theme.stylesheet()
