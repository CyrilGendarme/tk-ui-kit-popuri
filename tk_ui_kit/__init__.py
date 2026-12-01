"""Reusable Tkinter/ttk UI kit: dark theme, tab-feature system and widgets."""

from . import theme
from .theme import apply_theme
from .tab_system import (
    ConfigSubtabFeature,
    FeatureContext,
    FeatureRegistry,
    TabFeature,
    build_registered_tabs,
)
from .widgets import (
    AudioPreviewPlayer,
    HeaderLabel,
    InfoLabel,
    ScrollableFrame,
    SearchBar,
    SortableTreeview,
    TracksList,
)

__all__ = [
    "theme",
    "apply_theme",
    "ConfigSubtabFeature",
    "FeatureContext",
    "FeatureRegistry",
    "TabFeature",
    "build_registered_tabs",
    "AudioPreviewPlayer",
    "HeaderLabel",
    "InfoLabel",
    "ScrollableFrame",
    "SearchBar",
    "SortableTreeview",
    "TracksList",
]
