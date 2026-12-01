"""Bundled fonts (SIL Open Font License, see OFL-*.txt) and their registration.

`register_fonts` loads the bundled TTF files into Qt's application font
database (this process only, nothing is installed system-wide). It needs a
QGuiApplication and is safe to call repeatedly.
"""

from __future__ import annotations

import logging
from pathlib import Path

from PyQt6.QtGui import QFontDatabase, QGuiApplication

logger = logging.getLogger(__name__)

FONTS_DIR = Path(__file__).resolve().parent

DISPLAY_FAMILY = "Staatliches"  # titles, tabs, group titles, table headings
TEXT_FAMILY = "DM Sans"  # regular text

BUNDLED_FONT_FILES = (
    "Staatliches-Regular.ttf",
    "DMSans-Regular.ttf",
    "DMSans-Bold.ttf",
)

# Requested family name -> family name Qt reports for the loaded file.
_resolved: dict[str, str] = {}
_registered = False


def register_fonts() -> bool:
    """Load the bundled fonts into Qt. Returns True when all of them loaded.

    Raises RuntimeError when no QGuiApplication exists yet.
    """
    global _registered
    if _registered:
        return True
    if QGuiApplication.instance() is None:
        raise RuntimeError("register_fonts() needs a QApplication; create it first")

    ok = True
    for name in BUNDLED_FONT_FILES:
        font_id = QFontDatabase.addApplicationFont(str(FONTS_DIR / name))
        if font_id < 0:
            logger.warning("Could not load bundled font %s", name)
            ok = False
            continue
        for family in QFontDatabase.applicationFontFamilies(font_id):
            for wanted in (DISPLAY_FAMILY, TEXT_FAMILY):
                if family.lower().startswith(wanted.lower()):
                    _resolved.setdefault(wanted, family)

    if not ok:
        logger.warning("Bundled fonts not fully loaded; Qt will fall back to default fonts.")
    _registered = ok
    return ok


def resolve_family(family: str) -> str:
    """The family name Qt uses for `family` (the bundled name once loaded)."""
    return _resolved.get(family, family)


def fonts_available() -> bool:
    """True when both theme families are known to Qt."""
    families = set(QFontDatabase.families())
    return resolve_family(DISPLAY_FAMILY) in families and resolve_family(TEXT_FAMILY) in families
