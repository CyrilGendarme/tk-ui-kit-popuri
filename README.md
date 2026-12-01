# tk-ui-kit

Reusable Tkinter/ttk UI elements extracted from Rekordbox Collection Manager.

## Contents

- `tk_ui_kit.theme`: dark palette constants (`BG`, `ACCENT`, `FG_DIM`, fonts...) and `apply_theme(root)`, which sets up the `clam`-based ttk styles (`Accent.TButton`, `Dim.TLabel`, ...).
- `tk_ui_kit.tab_system`: `TabFeature` / `ConfigSubtabFeature` contracts and `build_registered_tabs` to build a notebook of pluggable feature tabs plus a shared "Configuration" tab.
- `tk_ui_kit.widgets`:
  - `TracksList`: searchable, sortable, optionally editable list of objects (any object with an `id` attribute; columns are attribute names).
  - `SortableTreeview`, `SearchBar`, `ScrollableFrame`, `InfoLabel`, `HeaderLabel`.
  - `LogView`: read-only scrolling log panel (`append(message)`, `clear()`, underlying `text`).
  - `ThemedListbox`: drop-in `tk.Listbox` with the theme colours.
  - `AudioPreviewPlayer`: play/stop/seek preview of an audio file (needs the `audio` extra).

## Install

As a git submodule, then install in editable mode:

```bash
git submodule add <repo-url> libs/tkinter-ui-kit
pip install -e libs/tkinter-ui-kit          # core widgets, no dependencies
pip install -e "libs/tkinter-ui-kit[audio]" # + AudioPreviewPlayer
```

## Usage

```python
import tkinter as tk
from tk_ui_kit import apply_theme, TracksList
from tk_ui_kit.theme import ACCENT

root = tk.Tk()
apply_theme(root)
lst = TracksList(root, columns=[("name", 240), ("artist", 180)])
lst.pack(fill="both", expand=True)
```

Note: `TracksList` always appends a `date_added` column when none is given.

## Qt (PyQt6) kit

`qt_ui_kit` is the PyQt6 counterpart of `tk_ui_kit`: same palette, fonts, spacing,
tab-feature system and widgets. It never imports `tkinter` or `tk_ui_kit`, and
`numpy` / `soundfile` / `sounddevice` are only imported by `AudioPreviewPlayer`.

```bash
pip install -e "libs/tkinter-ui-kit[qt]"        # PyQt6 kit
pip install -e "libs/tkinter-ui-kit[qt,audio]"  # + AudioPreviewPlayer playback
python -m qt_ui_kit.demo                        # gallery of every widget and variant
```

```python
import sys
from PyQt6.QtWidgets import QApplication, QLabel
from qt_ui_kit import AppShell, TracksList, apply_theme, accent_button, call_in_ui

app = QApplication(sys.argv)
apply_theme(app)                      # fonts, Fusion, palette, global style sheet: call first

shell = AppShell("My App", version="1.0")
tracks = TracksList(columns=[("name", 240), ("artist", 180)])
shell.notebook.addTab(tracks, "Tracks")
shell.add_header_button("Sync", lambda: shell.set_status("Syncing..."))
shell.show()

# From a worker thread: never touch widgets directly.
call_in_ui(shell.set_status, "Done.")
sys.exit(app.exec())
```

Variants are dynamic properties matched by the global style sheet; use the helpers
(they re-polish the widget and set the role's font):

```python
from qt_ui_kit import set_variant, set_role, set_invalid
set_variant(button, "accent")       # "accent" | "danger" | "success" | None
set_role(label, "dim")              # "dim" | "accent" | "mono" | "title" | "success" | "warning" | "danger"
set_role(frame, "card")             # "card" | "panel" (on a QFrame: plain QWidgets paint no background)
set_invalid(line_edit, True)        # danger border on inputs
```

Tabs, group-box titles and table headings get Staatliches with real letter spacing
(`QFont.setLetterSpacing`) automatically. A font set by the app on such a widget
after it is first shown is kept.

### Mapping tk_ui_kit -> qt_ui_kit

| tk_ui_kit / Tkinter | qt_ui_kit / PyQt6 |
|---|---|
| `apply_theme(root)` | `apply_theme(app)` (once, before building windows) |
| `theme.BG`, `ACCENT`, `FG_DIM`... `SPACE_*` | same names and values in `qt_ui_kit.theme` |
| `FONT_*` tuples used as `font=` | same tuples; `theme.font(FONT_HEAD)` -> `QFont` for `setFont` |
| `fonts_available(root)` | `qt_ui_kit.fonts.fonts_available()` |
| `track(text)` / `apply_tracking` (hair spaces) | not needed: real letter spacing on Staatliches fonts |
| `style="Accent.TButton"` / `Danger.TButton` / `Success.TButton` | `set_variant(btn, "accent" / "danger" / "success")` or `accent_button(text, parent, on_click)`, `danger_button`, `success_button` |
| `style="Dim.TLabel"` / `Accent.TLabel` / `Mono.TLabel` / `Title.TLabel` | `set_role(lbl, "dim" / "accent" / "mono" / "title")` or `dim_label(text)`, `accent_label`, `mono_label`, `title_label` |
| `Success.TLabel` / `Warning.TLabel` / `Danger.TLabel` | `set_role(lbl, "success" / "warning" / "danger")` |
| `style="Card.TFrame"` / `Panel.TFrame` | `QFrame` + `set_role(frame, "card" / "panel")` |
| `ttk.LabelFrame(text=...)` | `QGroupBox(title)` |
| `ttk.Button(command=f)` | `QPushButton(text)`; `btn.clicked.connect(lambda: f())` |
| `ttk.Entry` + `StringVar` | `QLineEdit`; `text()`, `setText()`, `textChanged` |
| `ttk.Entry(state="readonly")` | `QLineEdit.setReadOnly(True)` |
| `ttk.Combobox(state="readonly")` | `QComboBox`; `currentText()`, `currentIndexChanged` |
| `ttk.Spinbox` | `QSpinBox` / `QDoubleSpinBox` |
| `ttk.Checkbutton` + `BooleanVar` | `QCheckBox`; `isChecked()`, `toggled` |
| `ttk.Radiobutton` | `QRadioButton` (+ `QButtonGroup`) |
| `ttk.Scale` | `QSlider` (int range; map floats yourself) or `LabeledSlider` |
| `ttk.Progressbar` | `QProgressBar` (`setTextVisible(False)` for a thin bar) |
| `ttk.Separator` | `QFrame` with `setFrameShape(QFrame.Shape.HLine)` |
| `ttk.Notebook` / `notebook.add(frame, text=t)` | `QTabWidget` / `tabs.addTab(page, t)` |
| `ttk.Treeview` / `SortableTreeview` | `SortableTable(columns=[(name, width)])` |
| `tree.insert("", END, values=v)` | `table.insert(v, item_id=None, tags=None)` (or `insert_many(rows)`) |
| `tree.item(id, values=v)` / `update_item` | `table.update_item(id, values=v, tags=t)` |
| `tree.item(id)` / `tree.get_children()` / `tree.delete(...)` | `table.item(id)` / `table.get_children()` / `table.delete(*ids)` |
| `tree.selection()` / `selection_set` | `table.get_selection()` / `table.selection_set(ids)` |
| `tree.tag_configure(tag, foreground=...)` | `table.tag_configure(tag, foreground=..., background=...)` |
| `bind("<<TreeviewSelect>>")` | `table.selection_changed` signal (list of ids) |
| `bind("<Double-1>")` / `<Return>` on a row | `table.activated` signal (id) |
| `tree.see(id)` | `table.see(id)` |
| `identify_row` / `bbox` + placed `ttk.Entry` editor | `SortableTable(editable_columns={...})` + `cell_edited(id, column, text)` |
| `TracksList(parent, columns, ...)` | `TracksList(columns, ..., parent=None)`: same parameters and callbacks, plus signals `selection_changed`, `tracks_filtered`, `cell_edited` |
| `SearchBar(parent, on_search)` | `SearchBar(on_search, placeholder, width, label="", parent=None)`, signal `text_changed` |
| `ScrollableFrame(parent)` / `.get_frame()` | `ScrollableFrame()`; `get_frame()` (widget) / `get_layout()` (its QVBoxLayout) |
| `space_grid(container)` | layouts carry spacing: `vbox(...)`, `hbox(...)`, `form_layout(rows)`, `add_form_row` |
| `InfoLabel(parent, text, wraplength)` | `InfoLabel(text, wraplength, parent=None)` |
| `HeaderLabel(parent, text, size)` | `HeaderLabel(text, size=None, parent=None)` |
| `LogView(parent)` / `.append(msg)` / `.text` | `LogView(height, wrap, max_lines)` / `.append(msg, level=None)` (any thread) / `.text` (QPlainTextEdit) |
| read-only log `tk.Text` | `LogView`; `logging` -> `LogViewHandler(log_view)` |
| editable `tk.Text` | `TextEditor(text, mono=False)`: `get_text()`, `set_text()`, `clear()` |
| `ThemedListbox` / `tk.Listbox` | `QListWidget` (themed by the style sheet) |
| `AudioPreviewPlayer(parent, title)` / `.frame.grid(...)` | `AudioPreviewPlayer(title, parent=None)`: the widget is the QGroupBox, add it to a layout |
| `AppShell(root, title, version, status)` | `AppShell(title, version, status)` (a QMainWindow) |
| `shell.notebook` / `add_header_button(text, command, style=)` | `shell.notebook` (alias `tabs`) / `add_header_button(text, on_click, variant="accent")` |
| `shell.set_status(msg)` / `status_var` | `shell.set_status(msg)`, `shell.status()`, `shell.status_label` |
| non-notebook layout under the shell header | `shell.set_central(widget)` |
| `root.after(0, f)` from a worker thread | `call_in_ui(f, *args)` |
| `root.after(ms, f)` / `after_cancel(id)` | `timer = call_later(ms, f)` / `timer.stop()` |
| `messagebox.showinfo/askyesno` | `QMessageBox.information/question` (themed) |
| `filedialog.askopenfilename` | `QFileDialog.getOpenFileName` |
| `tk.Toplevel` dialog + `grab_set` | `QDialog` + `exec()` |
| `FeatureContext(root, notebook, ...)` / `TabFeature` / `ConfigSubtabFeature` / `build_registered_tabs` | same names in `qt_ui_kit`; pages are `QWidget`s added with `context.notebook.addTab(page, title)` |
| your-sets `MultiSelectCombobox` | `MultiSelectCombobox(values, on_change, max_display_items, presets)`, signal `selection_changed` |
| your-sets `LabeledEntry` / `LabeledSpinbox` / `LabeledScale` | `LabeledEntry` / `LabeledSpinbox` (`get()` returns a number) / `LabeledSlider` |
| your-sets `RangeInput` | `RangeInput(label="", width, help_text)`, signal `range_changed` |
| track-to-something `FrequencyRangeSelector` | `LogRangeSelector(min_value, max_value, min_ratio, label, format_value, enabled, on_change)` |
| `ttk` widget `state(["disabled"])` | `setEnabled(False)` |
| invalid input highlight | `set_invalid(widget, True)` |

Notes: Qt widgets take `parent` last (or are parented by the layout they are
added to). An exception escaping a PyQt slot aborts the process; `call_in_ui`
and `call_later` log callback errors instead.
