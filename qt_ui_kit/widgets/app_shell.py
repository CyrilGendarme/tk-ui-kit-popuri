"""Themed main window: header, central tab widget and status bar (tk AppShell)."""

from __future__ import annotations

from typing import Callable

from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStatusBar,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ..theme import FONT_TITLE, FONT_UI_SM, SPACE_LG, SPACE_SM, SPACE_XL, font, set_role, set_variant

HEADER_HEIGHT = 64
STATUS_HEIGHT = 30


class AppShell(QMainWindow):
    """Main window laid out as header / content / status bar.

    Add pages to `notebook` (alias `tabs`) with ``addTab(page, title)``,
    actions with `add_header_button`, and report progress with `set_status`.
    Apps whose content is not just tabs call `set_central(widget)`.
    `status_label` can take a role, e.g. ``set_role(shell.status_label, "danger")``.
    """

    def __init__(
        self,
        title: str,
        version: str = "",
        status: str = "Ready.",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)

        root = QWidget()
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # ── Header ───────────────────────────────────────────────────────
        self.header = QFrame()
        self.header.setObjectName("AppShellHeader")
        set_role(self.header, "panel")
        self.header.setFixedHeight(HEADER_HEIGHT)
        header_layout = QHBoxLayout(self.header)
        header_layout.setContentsMargins(SPACE_XL, 0, SPACE_XL, 0)
        header_layout.setSpacing(SPACE_SM)

        self.title_label = QLabel(title)
        self.title_label.setObjectName("AppShellTitle")
        self.title_label.setFont(font(FONT_TITLE))
        header_layout.addWidget(self.title_label)
        header_layout.addStretch(1)

        self._header_actions = QHBoxLayout()
        self._header_actions.setSpacing(SPACE_SM)
        header_layout.addLayout(self._header_actions)
        root_layout.addWidget(self.header)

        underline = QFrame()
        underline.setObjectName("AppShellUnderline")
        underline.setFixedHeight(2)
        root_layout.addWidget(underline)

        # ── Content ──────────────────────────────────────────────────────
        self.notebook = QTabWidget()
        self.notebook.setDocumentMode(True)
        self.tabs = self.notebook
        self._central: QWidget = self.notebook
        self._root_layout = root_layout
        root_layout.addWidget(self.notebook, 1)
        self.setCentralWidget(root)

        # ── Status bar ───────────────────────────────────────────────────
        status_bar = QStatusBar()
        status_bar.setSizeGripEnabled(False)
        status_bar.setFixedHeight(STATUS_HEIGHT)
        self.status_label = QLabel(status)
        self.status_label.setFont(font(FONT_UI_SM))
        self.status_label.setContentsMargins(SPACE_LG - SPACE_SM, 0, 0, 0)
        status_bar.addWidget(self.status_label, 1)
        self.version_label: QLabel | None = None
        if version:
            self.version_label = QLabel(version)
            self.version_label.setFont(font(FONT_UI_SM))
            self.version_label.setContentsMargins(0, 0, SPACE_LG - SPACE_SM, 0)
            status_bar.addPermanentWidget(self.version_label)
        self.setStatusBar(status_bar)

    def add_header_button(
        self, text: str, on_click: Callable[[], None], variant: str | None = "accent"
    ) -> QPushButton:
        """Add an action button to the right of the header (added right to left)."""
        button = QPushButton(text)
        set_variant(button, variant)
        button.clicked.connect(lambda _checked=False: on_click())
        self._header_actions.insertWidget(0, button)
        return button

    def add_header_widget(self, widget: QWidget) -> None:
        """Add any widget to the header actions (added right to left)."""
        self._header_actions.insertWidget(0, widget)

    def set_central(self, widget: QWidget) -> None:
        """Replace the content area (the tab widget by default) with `widget`."""
        if widget is self._central:
            return
        self._root_layout.replaceWidget(self._central, widget)
        self._central.hide()
        self._central = widget
        widget.show()

    def set_status(self, message: str) -> None:
        self.status_label.setText(message)

    def status(self) -> str:
        return self.status_label.text()
