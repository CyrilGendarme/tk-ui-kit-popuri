"""Widget gallery: ``python -m qt_ui_kit.demo``.

Shows every widget, variant and role of the kit in an AppShell. Options:
``--tab N`` opens tab N; ``--screenshot PATH`` renders the window to a PNG
and exits (works with QT_QPA_PLATFORM=offscreen).
"""

from __future__ import annotations

import argparse
import logging
import sys
from dataclasses import dataclass, field

from PyQt6 import sip
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QStandardItem, QStandardItemModel
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFrame,
    QGridLayout,
    QGroupBox,
    QLabel,
    QLineEdit,
    QListWidget,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QSlider,
    QSpinBox,
    QSplitter,
    QTreeView,
    QWidget,
)

from . import theme
from .tab_system import ConfigSubtabFeature, FeatureContext, TabFeature, build_registered_tabs
from .theme import (
    SPACE_LG,
    SPACE_MD,
    accent_button,
    accent_label,
    apply_theme,
    danger_button,
    dim_label,
    mono_label,
    set_invalid,
    set_role,
    success_button,
    title_label,
)
from .widgets import (
    AppShell,
    AudioPreviewPlayer,
    HeaderLabel,
    InfoLabel,
    LabeledEntry,
    LabeledSlider,
    LabeledSpinbox,
    LogRangeSelector,
    LogView,
    LogViewHandler,
    MultiSelectCombobox,
    RangeInput,
    ScrollableFrame,
    SearchBar,
    SortableTable,
    TextEditor,
    TracksList,
    form_layout,
    hbox,
    vbox,
)

logger = logging.getLogger("qt_ui_kit.demo")


@dataclass
class _Track:
    id: int
    name: str
    artist: str
    bpm: float
    year: int
    tags: list[str] = field(default_factory=list)
    date_added: str = "2026-11-30"


_TRACKS = [
    _Track(1, "Night Drive", "Aurora Lane", 124.0, 2021, ["house", "deep"]),
    _Track(2, "Track 10", "Kilo", 128.0, 2019, ["techno"]),
    _Track(3, "Track 2", "Kilo", 126.5, 2020, ["techno", "peak"]),
    _Track(4, "Glass Hours", "Mira Sol", 98.0, 2023, ["downtempo"]),
    _Track(5, "Signal", "Northbound", 132.0, 2018, ["trance"]),
    _Track(6, "Low Tide", "Aurora Lane", 118.0, 2022, ["house"]),
]


def _group(title: str, *items, layout=None) -> QGroupBox:
    box = QGroupBox(title)
    if layout is None:
        vbox(*items, parent=box)
    else:
        box.setLayout(layout)
    return box


class _ControlsFeature(TabFeature):
    name = "controls"

    def build_main_tab(self, context: FeatureContext) -> QWidget:
        page = ScrollableFrame()
        context.notebook.addTab(page, "Controls")
        grid = QGridLayout()
        grid.setHorizontalSpacing(SPACE_LG)
        grid.setVerticalSpacing(SPACE_LG)
        page.get_layout().addLayout(grid)

        disabled = QPushButton("Disabled")
        disabled.setEnabled(False)
        toggle = QPushButton("Checkable")
        toggle.setCheckable(True)
        toggle.setChecked(True)
        grid.addWidget(_group(
            "Buttons",
            hbox(QPushButton("Default"), accent_button("Accent"), None),
            hbox(danger_button("Danger"), success_button("Success"), None),
            hbox(toggle, disabled, None),
        ), 0, 0)

        grid.addWidget(_group(
            "Labels and roles",
            title_label("Title label"),
            accent_label("Accent label"),
            QLabel("Body text in DM Sans, the default font."),
            dim_label("Dim helper text, smaller and muted."),
            mono_label("/music/library/track_01.flac  00:03:42"),
            hbox(*(self._status_label(role) for role in ("success", "warning", "danger")), None),
        ), 0, 1)

        readonly = QLineEdit("Read-only value")
        readonly.setReadOnly(True)
        invalid = QLineEdit("not a number")
        set_invalid(invalid)
        placeholder = QLineEdit()
        placeholder.setPlaceholderText("Placeholder text")
        combo = QComboBox()
        combo.addItems(["House", "Techno", "Trance", "Downtempo"])
        spin = QSpinBox()
        spin.setRange(60, 200)
        spin.setValue(124)
        dspin = QDoubleSpinBox()
        dspin.setValue(0.75)
        form = form_layout([
            ("Text", QLineEdit("Editable text")),
            ("Placeholder", placeholder),
            ("Read-only", readonly),
            ("Invalid", invalid),
            ("Combo box", combo),
            ("Spin boxes", hbox(spin, dspin, None)),
        ])
        grid.addWidget(_group("Inputs", layout=form), 1, 0)

        checked = QCheckBox("Checked option")
        checked.setChecked(True)
        radio_a = QRadioButton("Radio A")
        radio_a.setChecked(True)
        disabled_check = QCheckBox("Disabled option")
        disabled_check.setEnabled(False)
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setValue(40)
        progress = QProgressBar()
        progress.setValue(62)
        grid.addWidget(_group(
            "Choices and progress",
            hbox(checked, QCheckBox("Unchecked"), disabled_check, None),
            hbox(radio_a, QRadioButton("Radio B"), None),
            slider,
            progress,
        ), 1, 1)

        card = QFrame()
        set_role(card, "card")
        vbox(HeaderLabel("Card frame"), InfoLabel("set_role(frame, 'card')"), margins=SPACE_MD, parent=card)
        panel = QFrame()
        set_role(panel, "panel")
        vbox(HeaderLabel("Panel frame"), InfoLabel("set_role(frame, 'panel')"), margins=SPACE_MD, parent=panel)
        editor = TextEditor("Editable TextEditor.\nSecond line.")
        editor.setFixedHeight(90)
        grid.addWidget(_group("Surfaces", hbox(card, panel), editor), 2, 0, 1, 2)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        return page

    @staticmethod
    def _status_label(role: str) -> QLabel:
        label = QLabel(role.capitalize())
        set_role(label, role)
        return label


class _TablesFeature(TabFeature):
    name = "tables"

    def build_main_tab(self, context: FeatureContext) -> QWidget:
        splitter = QSplitter(Qt.Orientation.Vertical)
        context.notebook.addTab(splitter, "Tables")

        tracks = TracksList(
            columns=[("name", 200), ("artist", 160), ("bpm", 80), ("year", 80), ("tags", 160)],
            editable_columns={"bpm", "year"},
            multiselect=True,
        )
        tracks.set_tracks(list(_TRACKS))
        tracks.sort_by("name")
        tracks.select_tracks([_TRACKS[0]])
        splitter.addWidget(_group("TracksList (search, sort, double-click bpm/year to edit)", tracks))

        table = SortableTable([("file", 260), ("status", 120), ("size_mb", 90)], selectmode="extended")
        table.tag_configure("missing", foreground=theme.DANGER)
        table.tag_configure("new", foreground=theme.SUCCESS)
        for i in range(1, 30):
            tags = ("missing",) if i % 7 == 0 else ("new",) if i % 5 == 0 else ()
            status = "missing" if "missing" in tags else "new" if tags else "ok"
            table.insert((f"track_{i}.flac", status, round(i * 7.3, 1)), tags=tags)
        table.sort_by("file")

        tree = QTreeView()
        model = QStandardItemModel()
        model.setHorizontalHeaderLabels(["Playlist"])
        for name, children in (("Warm-up", ["Night Drive", "Low Tide"]), ("Peak", ["Track 2", "Signal"])):
            parent_item = QStandardItem(name)
            for child in children:
                parent_item.appendRow(QStandardItem(child))
            model.appendRow(parent_item)
        tree.setModel(model)
        tree.expandAll()
        lst = QListWidget()
        lst.addItems(["QListWidget item", "Selected item", "Another item"])
        lst.setCurrentRow(1)

        bottom = QSplitter(Qt.Orientation.Horizontal)
        bottom.addWidget(_group("SortableTable with tags", table))
        bottom.addWidget(_group("QTreeView", tree))
        bottom.addWidget(_group("QListWidget", lst))
        bottom.setSizes([520, 260, 260])
        splitter.addWidget(bottom)
        return splitter


class _WidgetsFeature(TabFeature):
    name = "widgets"

    def build_main_tab(self, context: FeatureContext) -> QWidget:
        page = ScrollableFrame()
        context.notebook.addTab(page, "Widgets")
        grid = QGridLayout()
        grid.setHorizontalSpacing(SPACE_LG)
        grid.setVerticalSpacing(SPACE_LG)
        page.get_layout().addLayout(grid)

        multi = MultiSelectCombobox(
            ["House", "Techno", "Trance", "Downtempo", "Ambient"],
            presets={"Club": ["House", "Techno"]},
        )
        multi.set_selected(["House", "Techno", "Trance", "Ambient"])
        band = LogRangeSelector(
            20.0, 20000.0, min_ratio=1.1, label="Track this band",
            format_value=lambda hz: f"{hz / 1000:.1f} kHz" if hz >= 1000 else f"{hz:.0f} Hz",
            enabled=True,
        )
        band.set_range(40.0, 120.0)
        grid.addWidget(_group(
            "Form widgets",
            SearchBar(placeholder="Search tracks…"),
            multi,
            LabeledEntry("Name"),
            LabeledSpinbox("BPM", from_=60, to=200, value=124),
            LabeledSlider("Energy", value=0.65),
            RangeInput(label="Year"),
            band,
        ), 0, 0)

        grid.addWidget(AudioPreviewPlayer("Preview player"), 0, 1)

        log = LogView(height=8, max_lines=500)
        log.append("Section header", "header")
        log.append("Plain info line")
        log.append("Synced 42 tracks", "success")
        log.append("3 covers missing", "warning")
        log.append("Upload failed: timeout", "error")
        log.append("debug: cache hit", "dim")
        handler = LogViewHandler(log)
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.warning("Logged through LogViewHandler")
        logger.removeHandler(handler)
        grid.addWidget(_group("LogView", log), 1, 0, 1, 2)
        grid.setColumnStretch(0, 3)
        grid.setColumnStretch(1, 2)
        return page


class _AppearanceConfig(ConfigSubtabFeature):
    name = "appearance"
    config_tab_title = "Appearance"

    def build_main_tab(self, context: FeatureContext) -> None:
        return None

    def _create_config_widgets(self, context: FeatureContext, parent: QWidget) -> None:
        form = form_layout([
            ("Accent", mono_label(theme.ACCENT)),
            ("Display font", QLabel(theme.FONT_HEAD[0])),
            ("Text font", QLabel(theme.FONT_UI[0])),
        ])
        vbox(_group("Theme", layout=form), None, margins=SPACE_LG, parent=parent)


def build_demo() -> AppShell:
    """Build the gallery window (QApplication and apply_theme must exist)."""
    shell = AppShell("UI Kit Gallery", version="qt_ui_kit demo", status="Ready.")
    shell.add_header_button("Export", lambda: shell.set_status("Export clicked."))
    shell.add_header_button("Reset", lambda: shell.set_status("Reset clicked."), variant="danger")
    context = FeatureContext(root=shell, notebook=shell.notebook)
    build_registered_tabs(
        context, [_ControlsFeature(), _TablesFeature(), _WidgetsFeature(), _AppearanceConfig()]
    )
    shell.resize(1280, 900)
    return shell


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tab", type=int, default=0, help="index of the tab to open")
    parser.add_argument("--screenshot", help="save the window as PNG to this path and exit")
    args = parser.parse_args(argv)

    app = QApplication.instance() or QApplication(sys.argv[:1])
    apply_theme(app)
    shell = build_demo()
    shell.notebook.setCurrentIndex(args.tab)
    shell.show()
    if args.screenshot:
        def save() -> None:
            shell.grab().save(args.screenshot)
            app.quit()

        QTimer.singleShot(300, save)
    exit_code = app.exec()
    sip.delete(shell)  # destroy the window before the QApplication goes away
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
