"""Tab-feature system and the demo gallery."""

from __future__ import annotations

from PyQt6.QtWidgets import QLabel, QMainWindow, QTabWidget, QWidget

from qt_ui_kit import (
    ConfigSubtabFeature,
    FeatureContext,
    FeatureRegistry,
    TabFeature,
    build_registered_tabs,
)
from qt_ui_kit.demo import build_demo


class _Main(TabFeature):
    name = "main"

    def build_main_tab(self, context: FeatureContext) -> QWidget:
        page = QLabel("main")
        context.notebook.addTab(page, "Main")
        return page


class _Config(ConfigSubtabFeature):
    name = "config"
    config_tab_title = "Paths"

    def __init__(self) -> None:
        self.built_with: QWidget | None = None

    def build_main_tab(self, context: FeatureContext) -> None:
        return None

    def _create_config_widgets(self, context: FeatureContext, parent: QWidget) -> None:
        self.built_with = parent


def _titles(tabs: QTabWidget) -> list[str]:
    return [tabs.tabText(i) for i in range(tabs.count())]


def test_no_configuration_tab_without_config_features(app):
    window = QMainWindow()
    tabs = QTabWidget()
    registry = FeatureRegistry()
    registry.register(_Main())
    build_registered_tabs(FeatureContext(root=window, notebook=tabs), registry.all())
    assert _titles(tabs) == ["Main"]


def test_configuration_tab_with_subtabs(app):
    window = QMainWindow()
    tabs = QTabWidget()
    config = _Config()
    registry = FeatureRegistry()
    registry.extend([_Main(), config])
    build_registered_tabs(FeatureContext(root=window, notebook=tabs, controller="ctl"), registry.all())
    assert _titles(tabs) == ["Main", "Configuration"]
    config_notebook = tabs.widget(1).findChild(QTabWidget)
    assert _titles(config_notebook) == ["Paths"]
    assert config.built_with is config_notebook.widget(0)
    # Without a config notebook, a config feature builds nothing.
    assert config.build_config_tab(FeatureContext(root=window, notebook=tabs)) is None


def test_demo_renders(app, tmp_path):
    shell = build_demo()
    shell.show()
    app.processEvents()
    assert _titles(shell.notebook) == ["Controls", "Tables", "Widgets", "Configuration"]
    for index in range(shell.notebook.count()):
        shell.notebook.setCurrentIndex(index)
        app.processEvents()
        image = shell.grab()
        assert not image.isNull()
        assert image.save(str(tmp_path / f"tab{index}.png"))
    shell.close()
