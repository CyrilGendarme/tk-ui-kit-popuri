"""Reusable Tkinter/ttk UI kit: dark theme, tab-feature system and widgets."""

from . import theme
from .theme import apply_theme, apply_tracking, fonts_available, track
from .tab_system import (
    ConfigSubtabFeature,
    FeatureContext,
    FeatureRegistry,
    TabFeature,
    build_registered_tabs,
)
from .widgets import (
    AppShell,
    AudioPreviewPlayer,
    HeaderLabel,
    InfoLabel,
    LogView,
    ScrollableFrame,
    SearchBar,
    SortableTreeview,
    ThemedListbox,
    TracksList,
    space_grid,
)

__all__ = [
    "AppShell",
    "theme",
    "apply_theme",
    "fonts_available",
    "apply_tracking",
    "track",
    "ConfigSubtabFeature",
    "FeatureContext",
    "FeatureRegistry",
    "TabFeature",
    "build_registered_tabs",
    "AudioPreviewPlayer",
    "HeaderLabel",
    "InfoLabel",
    "LogView",
    "ScrollableFrame",
    "SearchBar",
    "SortableTreeview",
    "ThemedListbox",
    "TracksList",
    "space_grid",
]
