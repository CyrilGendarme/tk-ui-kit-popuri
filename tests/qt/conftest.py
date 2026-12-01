"""Shared fixtures for the qt_ui_kit tests (run headless: QT_QPA_PLATFORM=offscreen)."""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path
from typing import Callable

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import pytest  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

import qt_ui_kit  # noqa: E402


@pytest.fixture(scope="session")
def app() -> QApplication:
    application = QApplication.instance() or QApplication([])
    qt_ui_kit.apply_theme(application)
    return application


def wait_until(app: QApplication, predicate: Callable[[], bool], timeout: float = 3.0) -> bool:
    """Process events until `predicate()` is true or `timeout` seconds pass."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        app.processEvents()
        if predicate():
            return True
        time.sleep(0.005)
    return predicate()
