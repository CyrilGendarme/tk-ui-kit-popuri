"""
Generic tab-feature system (Qt counterpart of tk_ui_kit.tab_system).
Each feature can provide a main tab and an optional config tab.

A feature adds its page with ``context.notebook.addTab(page, title)``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Iterable, List, Optional

from PyQt6.QtWidgets import QTabWidget, QVBoxLayout, QWidget


@dataclass(frozen=True)
class FeatureContext:
    """Shared context passed to every feature at build time."""

    root: QWidget
    notebook: QTabWidget
    config_notebook: Optional[QTabWidget] = None
    controller: Optional[Any] = None


class TabFeature(ABC):
    """Base contract for a pluggable GUI feature."""

    name: str = "feature"

    @abstractmethod
    def build_main_tab(self, context: FeatureContext) -> Optional[QWidget]:
        """Create the main tab page and add it with ``context.notebook.addTab``."""

    def build_config_tab(self, context: FeatureContext) -> Optional[QWidget]:
        """Create and register an optional configuration tab for this feature."""
        return None

    def _create_widgets(self, context: FeatureContext, parent: QWidget):
        """Optional helper used by features that build widgets in one place."""
        return None

    def _refresh_display(self):
        """Optional callback for features that expose a refresh operation."""
        return None


class ConfigSubtabFeature(TabFeature):
    """Template feature for config views rendered as subtabs."""

    config_tab_title: str = "Configuration"

    def build_config_tab(self, context: FeatureContext) -> Optional[QWidget]:
        """Create a config subtab under the shared Configuration tab."""
        if context.config_notebook is None:
            return None

        config_page = QWidget()
        context.config_notebook.addTab(config_page, self.config_tab_title)
        self._create_config_widgets(context, config_page)
        return config_page

    def _create_config_widgets(self, context: FeatureContext, parent: QWidget) -> None:
        """Populate a config subtab. Override in concrete features."""
        return None


class FeatureRegistry:
    """Simple in-memory registry for feature instances."""

    def __init__(self):
        self._features: List[TabFeature] = []

    def register(self, feature: TabFeature) -> None:
        self._features.append(feature)

    def extend(self, features: Iterable[TabFeature]) -> None:
        self._features.extend(features)

    def all(self) -> List[TabFeature]:
        return list(self._features)


def build_registered_tabs(context: FeatureContext, features: Iterable[TabFeature]) -> None:
    """Build all tabs exposed by features in registration order.

    A "Configuration" tab holding the features' config subtabs is added last,
    only when at least one feature provides a config tab.
    """
    feature_list = list(features)

    for feature in feature_list:
        feature.build_main_tab(context)

    configuration_tab = QWidget()
    layout = QVBoxLayout(configuration_tab)
    layout.setContentsMargins(0, 0, 0, 0)
    config_notebook = QTabWidget(configuration_tab)
    layout.addWidget(config_notebook)

    config_context = FeatureContext(
        root=context.root,
        notebook=context.notebook,
        config_notebook=config_notebook,
        controller=context.controller,
    )

    has_config_subtabs = False
    for feature in feature_list:
        if feature.build_config_tab(config_context) is not None:
            has_config_subtabs = True

    if has_config_subtabs:
        context.notebook.addTab(configuration_tab, "Configuration")
    else:
        configuration_tab.deleteLater()
