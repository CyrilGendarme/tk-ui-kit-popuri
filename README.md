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
