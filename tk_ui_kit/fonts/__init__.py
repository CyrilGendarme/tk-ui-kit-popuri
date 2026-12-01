"""Bundled fonts (SIL Open Font License, see OFL-*.txt) and their registration.

Tk can only use fonts known to the OS. `register_bundled_fonts` makes the
bundled TTF files available to the current process only (nothing is installed
system-wide). Supported: Windows (GDI) and Linux (fontconfig). Elsewhere the
fonts must be installed manually; Tk falls back to its default font otherwise.
"""

from __future__ import annotations

import ctypes
import ctypes.util
import logging
import sys
from pathlib import Path

logger = logging.getLogger(__name__)

FONTS_DIR = Path(__file__).resolve().parent

DISPLAY_FAMILY = "Staatliches"  # titles, tabs, headings
TEXT_FAMILY = "DM Sans"  # regular text

BUNDLED_FONT_FILES = (
    "Staatliches-Regular.ttf",
    "DMSans-Regular.ttf",
    "DMSans-Bold.ttf",
)

_registered = False


def register_bundled_fonts() -> bool:
    """Register the bundled fonts for this process. Safe to call repeatedly."""
    global _registered
    if _registered:
        return True

    paths = [FONTS_DIR / name for name in BUNDLED_FONT_FILES if (FONTS_DIR / name).is_file()]
    ok = bool(paths)
    for path in paths:
        try:
            if sys.platform == "win32":
                ok &= _register_windows(path)
            elif sys.platform.startswith("linux"):
                ok &= _register_fontconfig(path)
            else:
                ok = False
        except Exception:
            logger.exception("Could not register font %s", path.name)
            ok = False

    if not ok:
        logger.warning("Bundled fonts not fully registered; Tk will fall back to default fonts.")
    _registered = ok
    return ok


def _register_windows(path: Path) -> bool:
    FR_PRIVATE = 0x10  # visible to this process only, removed when it exits
    added = ctypes.windll.gdi32.AddFontResourceExW(str(path), FR_PRIVATE, 0)
    return added > 0


def _register_fontconfig(path: Path) -> bool:
    lib_name = ctypes.util.find_library("fontconfig")
    if not lib_name:
        return False
    fontconfig = ctypes.CDLL(lib_name)
    fontconfig.FcConfigAppFontAddFile.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    return bool(fontconfig.FcConfigAppFontAddFile(None, str(path).encode()))
