"""Read-only log panel (tk LogView), a logging handler for it, and TextEditor."""

from __future__ import annotations

import logging

from PyQt6 import sip
from PyQt6.QtGui import QColor, QFont, QTextCharFormat, QTextCursor
from PyQt6.QtWidgets import QPlainTextEdit, QVBoxLayout, QWidget

from ..theme import (
    ACCENT_TEXT,
    DANGER,
    FG,
    FG_DIM,
    FONT_MONO,
    FONT_MONO_SM,
    SUCCESS,
    WARNING,
    font,
)
from ..ui_thread import call_in_ui, is_ui_thread

# level -> (colour, bold)
LOG_LEVELS: dict[str, tuple[str, bool]] = {
    "info": (FG, False),
    "success": (SUCCESS, False),
    "warning": (WARNING, False),
    "error": (DANGER, False),
    "dim": (FG_DIM, False),
    "header": (ACCENT_TEXT, True),
}


class LogView(QWidget):
    """Scrolling, read-only text log in the kit's mono font.

    `append(message, level=None)` adds a line and scrolls to it; it may be
    called from any thread (calls from other threads are queued to the GUI
    thread). `level` colours the line: "info", "success", "warning", "error",
    "dim" or "header" (accent, bold). With `max_lines`, the oldest lines are
    dropped beyond that count. The QPlainTextEdit is exposed as `text`.
    `height` is the preferred number of visible lines.
    """

    def __init__(
        self,
        height: int = 12,
        wrap: bool = False,
        max_lines: int = 0,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.text = QPlainTextEdit()
        self.text.setReadOnly(True)
        self.text.setFont(font(FONT_MONO_SM))
        self.text.setLineWrapMode(
            QPlainTextEdit.LineWrapMode.WidgetWidth if wrap else QPlainTextEdit.LineWrapMode.NoWrap
        )
        self.text.setMaximumBlockCount(max(0, max_lines))
        line = self.text.fontMetrics().lineSpacing()
        self.text.setMinimumHeight(line * min(height, 4) + 16)
        self._preferred_height = line * height + 16
        layout.addWidget(self.text)

    def sizeHint(self):  # noqa: N802 (Qt API)
        hint = super().sizeHint()
        hint.setHeight(self._preferred_height)
        return hint

    def append(self, message: str, level: str | None = None) -> None:
        """Add `message` as a new line (coloured by `level`) and scroll to the end."""
        if level is not None and level not in LOG_LEVELS:
            raise ValueError(f"unknown log level {level!r}; expected one of {tuple(LOG_LEVELS)}")
        if is_ui_thread():
            self._append(message, level)
        else:
            call_in_ui(self._append_if_alive, message, level)

    def _append_if_alive(self, message: str, level: str | None) -> None:
        if not sip.isdeleted(self):
            self._append(message, level)

    def _append(self, message: str, level: str | None) -> None:
        colour, bold = LOG_LEVELS[level or "info"]
        fmt = QTextCharFormat()
        fmt.setForeground(QColor(colour))
        fmt.setFontWeight(QFont.Weight.Bold if bold else QFont.Weight.Normal)

        document = self.text.document()
        cursor = QTextCursor(document)
        cursor.movePosition(QTextCursor.MoveOperation.End)
        if not document.isEmpty():
            cursor.insertBlock()
        cursor.insertText(message, fmt)

        bar = self.text.verticalScrollBar()
        bar.setValue(bar.maximum())

    def set_max_lines(self, max_lines: int) -> None:
        """Keep at most `max_lines` lines (0 = unlimited)."""
        self.text.setMaximumBlockCount(max(0, max_lines))

    def get_text(self) -> str:
        """The whole log as plain text."""
        return self.text.toPlainText()

    def clear(self) -> None:
        self.text.clear()


class LogViewHandler(logging.Handler):
    """logging.Handler writing records to a LogView, coloured by level.

    Safe from any thread. DEBUG lines are dim, WARNING orange, ERROR and
    above red.
    """

    def __init__(
        self,
        log_view: LogView,
        level: int = logging.NOTSET,
        fmt: str = "%(asctime)s %(levelname)-7s %(message)s",
        datefmt: str = "%H:%M:%S",
    ) -> None:
        super().__init__(level)
        self.log_view = log_view
        self.setFormatter(logging.Formatter(fmt, datefmt))

    def emit(self, record: logging.LogRecord) -> None:
        if sip.isdeleted(self.log_view):
            return
        if record.levelno >= logging.ERROR:
            level = "error"
        elif record.levelno >= logging.WARNING:
            level = "warning"
        elif record.levelno >= logging.INFO:
            level = "info"
        else:
            level = "dim"
        try:
            self.log_view.append(self.format(record), level)
        except Exception:
            self.handleError(record)


class TextEditor(QPlainTextEdit):
    """Editable plain-text area in the theme (editable tk.Text).

    `mono` switches to the kit's mono font.
    """

    def __init__(self, text: str = "", mono: bool = False, parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        if mono:
            self.setFont(font(FONT_MONO))

    def get_text(self) -> str:
        return self.toPlainText()

    def set_text(self, text: str) -> None:
        self.setPlainText(text)
