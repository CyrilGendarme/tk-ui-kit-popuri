"""Every widget builds and behaves like its tk counterpart."""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass, field

import pytest
from PyQt6.QtCore import QPoint, QPointF, Qt
from PyQt6.QtGui import QWheelEvent
from PyQt6.QtWidgets import QApplication, QLabel, QSpinBox, QWidget

from qt_ui_kit import (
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
    MultiSelectDialog,
    RangeInput,
    ScrollableFrame,
    SearchBar,
    SortableTable,
    TextEditor,
    TracksList,
    form_layout,
    hbox,
    natural_sort_key,
    vbox,
)
from qt_ui_kit import theme

from .conftest import wait_until


@dataclass
class Track:
    id: int
    name: str
    artist: str = ""
    bpm: float | None = None
    year: int | None = None
    tags: list[str] = field(default_factory=list)
    date_added: str = ""


def _tracks() -> list[Track]:
    return [
        Track(1, "Track 10", "Kilo", 128.0, 2019, ["techno"]),
        Track(2, "Track 2", "Kilo", 90.0, 2020, ["techno", "peak"]),
        Track(3, "Glass", "Mira", 124.5, 2023, ["downtempo"]),
        Track(4, "Signal", "North", None, None, []),
    ]


# ── Construction ─────────────────────────────────────────────────────────
def test_every_widget_constructs(app):
    widgets: list[QWidget] = [
        AppShell("App", version="1.0"),
        AudioPreviewPlayer(),
        HeaderLabel("Header"),
        InfoLabel("Info", wraplength=200),
        LabeledEntry("Name"),
        LabeledSlider("Gain"),
        LabeledSpinbox("BPM", decimals=1),
        LogRangeSelector(20.0, 20000.0),
        LogView(),
        TextEditor(mono=True),
        MultiSelectCombobox(["a", "b"]),
        RangeInput(label="Year"),
        ScrollableFrame(),
        SearchBar(label="Find"),
        SortableTable([("a", 100)]),
        TracksList(["name"]),
    ]
    for widget in widgets:
        widget.show()
    app.processEvents()
    for widget in widgets:
        widget.close()
    holder = QWidget()
    vbox(QLabel("a"), hbox(QLabel("b"), None), 10, parent=holder)
    form = form_layout([("Label", QLabel("field"))])
    assert form.rowCount() == 1


def test_labels(app):
    info = InfoLabel("help", wraplength=120)
    assert info.property("role") == "dim" and info.wordWrap() and info.maximumWidth() == 120
    header = HeaderLabel("Head", size=10)
    assert header.property("role") == "accent" and header.font().pointSize() == 10


# ── AppShell ─────────────────────────────────────────────────────────────
def test_app_shell(app):
    shell = AppShell("Title", version="v1", status="Starting")
    assert shell.tabs is shell.notebook
    assert shell.status() == "Starting"
    shell.set_status("Done")
    assert shell.status_label.text() == "Done"
    hits = []
    first = shell.add_header_button("First", lambda: hits.append("first"))
    second = shell.add_header_button("Second", lambda: hits.append("second"), variant="danger")
    assert first.property("variant") == "accent" and second.property("variant") == "danger"
    first.click()
    assert hits == ["first"]
    shell.add_header_widget(QLabel("x"))
    page = QLabel("custom")
    shell.set_central(page)
    shell.show()
    app.processEvents()
    assert page.isVisible() and not shell.notebook.isVisible()
    theme.set_role(shell.status_label, "danger")
    assert shell.status_label.property("role") == "danger"
    shell.close()


# ── SortableTable ────────────────────────────────────────────────────────
def test_natural_sort_key():
    values = ["track 10", "track 2", "", "3", "10", "Alpha", None]
    assert sorted(values, key=natural_sort_key) == ["3", "10", "Alpha", "track 2", "track 10", "", None]


def test_sortable_table_basics(app):
    table = SortableTable([("name", 120), ("bpm", 60)], selectmode="extended")
    first = table.insert(("b", "10"))
    second = table.insert(("a", "9"), item_id="custom", tags=("hot",))
    assert second == "custom"
    assert table.get_children() == (first, "custom")
    assert table.item("custom") == {"values": ("a", "9"), "tags": ("hot",)}
    assert table.item(first, "values") == ("b", "10")
    assert table.model.headerData(0, Qt.Orientation.Horizontal) == "name"
    with pytest.raises(ValueError):
        table.insert(("dup",), item_id="custom")

    table.sort_by("bpm")
    assert table.get_children() == ("custom", first)  # numeric: 9 < 10
    assert table.model.headerData(1, Qt.Orientation.Horizontal).endswith("▲")
    table.view.horizontalHeader().sectionClicked.emit(1)  # same column: reverse
    assert table.sort_reverse is True
    assert table.get_children() == (first, "custom")

    table.set_sort_function("name", lambda value: -ord(value))
    table.sort_by("name")
    assert table.get_children() == (first, "custom")

    seen = []
    table.selection_changed.connect(seen.append)
    table.selection_set(["custom"])
    assert table.get_selection() == ["custom"]
    assert seen[-1] == ["custom"]
    table.selection_remove("custom")
    assert table.get_selection() == []

    table.update_item(first, values=("z", "1"))
    assert table.item(first, "values") == ("z", "1")
    table.tag_configure("hot", foreground=theme.DANGER)
    row = table.model.row_of("custom")
    assert table.model.data(table.model.index(row, 0), Qt.ItemDataRole.ForegroundRole).name().upper() == theme.DANGER

    activated = []
    table.activated.connect(activated.append)
    table.view.activated.emit(table.model.index(table.model.row_of(first), 0))
    assert activated == [first]

    table.delete(first)
    assert table.get_children() == ("custom",)
    table.clear()
    assert table.get_children() == ()


def test_sortable_table_external_sort(app):
    calls = []
    table = SortableTable([("a", 50)], on_sort=calls.append)
    ids = table.insert_many([("b",), ("a",)])
    table.sort_by("a")
    assert calls == ["a"]
    assert table.get_children() == tuple(ids)  # caller sorts, table does not


def test_sortable_table_10k_rows_fast(app):
    table = SortableTable([("name", 200), ("bpm", 80), ("year", 80)], selectmode="extended")
    table.show()
    rows = [(f"track {i}", str(60 + i % 140), str(1950 + i % 75)) for i in range(10_000)]
    start = time.perf_counter()
    ids = table.insert_many(rows[:5_000])
    ids += [table.insert(values) for values in rows[5_000:]]
    table.sort_by("name")
    table.sort_by("bpm", reverse=True)
    table.selection_set(ids[::10])
    app.processEvents()
    elapsed = time.perf_counter() - start
    assert len(table.get_children()) == 10_000
    assert len(table.get_selection()) == 1_000
    assert table.get_children()[0] in {ids[i] for i in range(10_000) if rows[i][1] == "199"}
    assert elapsed < 1.5, f"10k rows took {elapsed:.2f}s"
    table.close()


def test_sortable_table_edit(app):
    table = SortableTable([("name", 100), ("note", 100)], editable_columns={"note"})
    item = table.insert(("x", "old"))
    edits = []
    table.cell_edited.connect(lambda *args: edits.append(args))
    index_name = table.model.index(0, 0)
    index_note = table.model.index(0, 1)
    assert not table.model.flags(index_name) & Qt.ItemFlag.ItemIsEditable
    assert table.model.flags(index_note) & Qt.ItemFlag.ItemIsEditable
    table.model.setData(index_note, "new")
    assert edits == [(item, "note", "new")]
    assert table.item(item, "values") == ("x", "new")


# ── TracksList ───────────────────────────────────────────────────────────
def test_tracks_list_columns_and_search(app):
    filtered = []
    tracks = TracksList(
        columns=[("name", 150), "artist", "bpm", "year", "tags"],
        on_filter_changed=filtered.append,
    )
    assert [c for c, _ in tracks._column_defs][-1] == "date_added"
    assert tracks._column_defs[1] == ("artist", 200)
    data = _tracks()
    tracks.set_tracks(data)
    assert tracks.get_tracks() == data
    assert len(tracks.table.get_children()) == 4
    assert filtered[-1] == data

    tracks.search_bar.set_text("kilo")
    assert [t.id for t in tracks.get_visible_tracks()] == [1, 2]
    tracks.search_bar.set_text("PEAK")  # list attributes are searchable, case-insensitive
    assert [t.id for t in tracks.get_visible_tracks()] == [2]
    tracks.search_bar.clear()
    assert len(tracks.get_visible_tracks()) == 4


def test_tracks_list_filters(app):
    tracks = TracksList(columns=["name", "artist"], filter={"artist": "^ki"})
    tracks.set_tracks(_tracks())
    assert {t.id for t in tracks.get_visible_tracks()} == {1, 2}
    tracks.update_filter(name="10")
    assert [t.id for t in tracks.get_visible_tracks()] == [1]
    tracks.set_filter({"name": "("})  # malformed regex: substring match
    assert tracks.get_visible_tracks() == []
    tracks.clear_filter()
    assert len(tracks.get_visible_tracks()) == 4


def test_tracks_list_sorting(app):
    tracks = TracksList(columns=["name", "bpm"])
    tracks.set_tracks(_tracks())
    tracks.sort_by("bpm")
    assert [t.id for t in tracks.get_visible_tracks()] == [2, 3, 1, 4]  # None last
    tracks.table.view.horizontalHeader().sectionClicked.emit(1)  # reverse
    assert [t.id for t in tracks.get_visible_tracks()] == [4, 1, 3, 2]
    tracks.sort_by("name")
    assert [t.name for t in tracks.get_visible_tracks()] == ["Glass", "Signal", "Track 10", "Track 2"]


def test_tracks_list_selection(app):
    selected = []
    tracks = TracksList(columns=["name"], on_select=selected.append, multiselect=True)
    signalled = []
    tracks.selection_changed.connect(signalled.append)
    data = _tracks()
    tracks.set_tracks(data)
    assert selected[-1] is None  # render resets the selection
    tracks.select_tracks([data[2], data[0]])
    assert {t.id for t in tracks.get_selected_tracks()} == {1, 3}
    assert tracks.selected_track in (data[0], data[2])
    assert signalled[-1] is tracks.selected_track
    tracks.set_tracks(data)
    assert tracks.get_selected_tracks() == [] and selected[-1] is None


def test_tracks_list_edit_coercion(app):
    edited = []
    tracks = TracksList(
        columns=["name", "bpm", "year", "tags"],
        editable_columns={"bpm", "year", "tags", "name"},
        on_cell_edited=lambda *args: edited.append(args),
    )
    data = _tracks()
    tracks.set_tracks(data)
    table = tracks.table
    item = tracks._track_to_item["1"]
    row = table.model.row_of(item)
    col = {name: i for i, name in enumerate(table.model.columns)}

    table.model.setData(table.model.index(row, col["year"]), " 2001 ")
    assert data[0].year == 2001 and edited[-1] == (data[0], "year", 2001)
    table.model.setData(table.model.index(row, col["bpm"]), "126.5")
    assert data[0].bpm == 126.5
    table.model.setData(table.model.index(row, col["tags"]), "a, b ,, c")
    assert data[0].tags == ["a", "b", "c"]
    assert table.item(item, "values")[col["tags"]] == "a, b, c"
    table.model.setData(table.model.index(row, col["name"]), "  New name ")
    assert data[0].name == "New name"
    table.model.setData(table.model.index(row, col["year"]), "")
    assert data[0].year is None

    count = len(edited)
    table.model.setData(table.model.index(row, col["bpm"]), "fast")  # rejected
    assert data[0].bpm == 126.5 and len(edited) == count
    assert table.item(item, "values")[col["bpm"]] == "126.5"
    assert TracksList._coerce_attr_value(data[0], "year", "1999") == 1999


# ── SearchBar / ScrollableFrame ──────────────────────────────────────────
def test_search_bar(app):
    seen = []
    bar = SearchBar(on_search=seen.append, placeholder="Find…")
    emitted = []
    bar.text_changed.connect(emitted.append)
    bar.entry.setText("abc")
    assert seen == ["abc"] and emitted == ["abc"] and bar.get_text() == "abc"
    bar.clear()
    assert seen[-1] == "" and bar.get_text() == ""
    assert bar.entry.placeholderText() == "Find…"


def test_scrollable_frame_wheel_scrolls_over_unfocused_spinbox(app):
    frame = ScrollableFrame()
    frame.resize(300, 200)
    spin = QSpinBox()
    spin.setValue(5)
    frame.get_layout().addWidget(spin)
    for i in range(40):
        frame.get_layout().addWidget(QLabel(f"row {i}"))
    frame.show()
    app.processEvents()
    spin.clearFocus()
    assert not spin.hasFocus()
    assert frame.get_frame() is frame.widget()
    assert frame.get_frame().layout().contentsMargins().left() == theme.SPACE_LG
    event = QWheelEvent(
        QPointF(5, 5), QPointF(5, 5), QPoint(0, 0), QPoint(0, -120),
        Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False,
    )
    QApplication.sendEvent(spin, event)
    assert spin.value() == 5
    assert frame.verticalScrollBar().value() > 0
    spin.setFocus()  # a focused spin box keeps the wheel
    QApplication.sendEvent(spin, event)
    assert spin.value() == 4
    frame.close()


# ── LogView / TextEditor / threading ─────────────────────────────────────
def test_log_view_levels_and_trimming(app):
    log = LogView(max_lines=3)
    log.append("one")
    log.append("two", "success")
    log.append("three", "header")
    log.append("four", "error")
    assert log.get_text().splitlines() == ["two", "three", "four"]
    assert log.text.isReadOnly()
    block = log.text.document().lastBlock()
    assert block.charFormat().foreground().color().name().upper() == theme.DANGER or \
        block.begin().fragment().charFormat().foreground().color().name().upper() == theme.DANGER
    with pytest.raises(ValueError):
        log.append("x", "loud")
    log.clear()
    assert log.get_text() == ""


def test_log_view_append_from_worker_thread(app):
    log = LogView()
    worker = threading.Thread(target=lambda: [log.append(f"line {i}", "dim") for i in range(5)])
    worker.start()
    worker.join()
    assert wait_until(app, lambda: log.get_text().count("line") == 5)
    assert log.get_text().splitlines()[0] == "line 0"


def test_log_view_handler(app):
    log = LogView()
    handler = LogViewHandler(log, fmt="%(levelname)s %(message)s")
    logger = logging.getLogger("qt_ui_kit.tests.handler")
    logger.addHandler(handler)
    logger.setLevel(logging.DEBUG)
    try:
        logger.warning("careful")
        thread = threading.Thread(target=lambda: logger.error("boom"))
        thread.start()
        thread.join()
        assert wait_until(app, lambda: "ERROR boom" in log.get_text())
        assert "WARNING careful" in log.get_text()
    finally:
        logger.removeHandler(handler)


def test_text_editor(app):
    editor = TextEditor("hello", mono=True)
    assert editor.get_text() == "hello" and not editor.isReadOnly()
    assert editor.font().styleHint() == editor.font().StyleHint.TypeWriter
    editor.set_text("a\nb")
    assert editor.get_text() == "a\nb"
    editor.clear()
    assert editor.get_text() == ""


def test_call_in_ui_and_call_later(app):
    from qt_ui_kit import call_in_ui, call_later, is_ui_thread

    results = []
    assert is_ui_thread()

    def worker():
        results.append(("worker", is_ui_thread()))
        call_in_ui(lambda value: results.append(("ui", is_ui_thread(), value)), 42)
        call_later(10, lambda: results.append(("later-from-worker", is_ui_thread())))

    thread = threading.Thread(target=worker)
    thread.start()
    thread.join()
    timer = call_later(20, lambda: results.append(("later", is_ui_thread())))
    assert timer is not None
    cancelled = call_later(10, lambda: results.append(("cancelled",)))
    cancelled.stop()
    call_in_ui(lambda: 1 / 0)  # logged, does not abort the process
    assert wait_until(app, lambda: len(results) == 4)
    app.processEvents()
    assert ("worker", False) in results
    assert ("ui", True, 42) in results
    assert ("later", True) in results
    assert ("later-from-worker", True) in results
    assert ("cancelled",) not in results


# ── Form widgets ─────────────────────────────────────────────────────────
def test_multiselect_combobox(app):
    changes = []
    combo = MultiSelectCombobox(["d", "a", "c", "b"], on_change=changes.append, max_display_items=2)
    assert combo.field.text() == "(none selected)"
    combo.set_selected(["c", "a", "zz"])
    assert combo.get_selected() == ["c", "a"]
    assert combo.field.text() == "a, c"
    combo.set_selected(["a", "b", "c"])
    assert combo.field.text() == "a, b ... (+1 more)"
    assert "• c" in combo.field.toolTip()
    combo.set_values(["a", "b"])
    assert combo.get_selected() == ["a", "b"]

    dialog = MultiSelectDialog(["x", "y", "xy"], ["y"], presets={"Only x": ["x"]})
    assert dialog.selected_values() == ["y"]
    dialog.filter_edit.setText("x")
    assert dialog.info_label.text() == "Showing 2 of 3 options:"
    dialog._set_visible(Qt.CheckState.Checked)
    assert sorted(dialog.selected_values()) == ["x", "xy", "y"]
    dialog.apply_preset(["x"])
    assert dialog.selected_values() == ["x"]

    emitted = []
    combo.selection_changed.connect(emitted.append)
    combo._commit(["b"])
    assert changes[-1] == ["b"] and emitted[-1] == ["b"]


def test_labeled_controls(app):
    entry = LabeledEntry("Name")
    entry.set("abc")
    assert entry.get() == "abc" and entry.label.text() == "Name"

    spin = LabeledSpinbox("BPM", from_=60, to=200, value=124)
    assert spin.get() == 124
    spin.set(500)
    assert spin.get() == 200
    dspin = LabeledSpinbox("Gain", from_=0, to=1, decimals=2, step=0.1, value=0.25)
    assert dspin.get() == pytest.approx(0.25)

    moved = []
    slider = LabeledSlider("Energy", from_=0.0, to=2.0, value=0.5, command=moved.append)
    assert slider.get() == 0.5 and slider.value_label.text() == "0.50"
    slider.slider.setValue(slider.slider.maximum())
    assert slider.get() == pytest.approx(2.0) and moved[-1] == pytest.approx(2.0)
    assert slider.value_label.text() == "2.00"
    slider.set(5)
    assert slider.get() == 2.0


def test_range_input(app):
    ranges = []
    rng = RangeInput()
    rng.range_changed.connect(ranges.append)
    assert rng.get_range() == (None, None)
    rng.set_range("1", "")
    assert rng.get_range() == ("1", None)
    rng.max_entry.setText(" 9 ")
    assert rng.get_range() == ("1", "9") and ranges[-1] == ("1", "9")
    rng.clear()
    assert rng.get_range() == (None, None)


def test_log_range_selector(app):
    changes = []
    selector = LogRangeSelector(
        20.0, 20000.0, min_ratio=1.1, label="Band",
        format_value=lambda hz: f"{hz:.0f} Hz", on_change=changes.append,
    )
    assert selector.get_range() is None
    selector.set_range(40.0, 120.0)
    assert changes == []  # disabled: no notification
    assert selector.get_values() == (40.0, 120.0)
    assert selector.min_label.text() == "40 Hz"
    selector.set_enabled(True)
    assert changes[-1] == (40.0, 120.0)
    signalled = []
    selector.range_changed.connect(signalled.append)
    selector.min_slider.setValue(selector.max_slider.value())  # drag min onto max
    low, high = selector.get_range()
    assert low * 1.1 <= high + 1e-9 and signalled[-1] == (low, high)
    selector.set_enabled(False)
    assert changes[-1] is None
    with pytest.raises(ValueError):
        LogRangeSelector(0.0, 10.0)


# ── Audio ────────────────────────────────────────────────────────────────
def test_audio_preview_player_api(app, tmp_path):
    player = AudioPreviewPlayer("Preview")
    assert player.title() == "Preview"
    assert player.load_audio(tmp_path / "missing.wav") is False
    with pytest.raises(RuntimeError):
        player.play()
    player.play_btn.click()  # shows the reason instead of raising
    assert player.status != ""
    player.stop()
    player.seek_to(3.0)


def test_info_label_wrapped_not_clipped_in_scroll_area(app):
    from qt_ui_kit import InfoLabel, ScrollableFrame

    area = ScrollableFrame()
    label = InfoLabel("word " * 200, wraplength=300)
    area.get_layout().addWidget(label)
    area.resize(320, 200)
    area.show()
    app.processEvents()
    assert label.height() >= label.heightForWidth(label.width()) > 0
    area.close()
