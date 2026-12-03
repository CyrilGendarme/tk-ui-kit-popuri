"""The app-wide font filter must be removed before PyQt's exit cleanup.

Left installed, it made apps with combo boxes in scrolling tabs segfault on
exit (PyQt wrapped Qt-internal widgets Qt was already destroying).
"""

import subprocess
import sys
import textwrap
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def test_polisher_removed_by_exit_hook():
    script = textwrap.dedent(
        f"""
        import atexit, os, sys
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        sys.path.insert(0, {str(REPO)!r})
        from PyQt6.QtWidgets import QApplication
        from qt_ui_kit import apply_theme, theme
        app = QApplication(sys.argv)
        apply_theme(app)
        assert theme._polisher is not None
        theme._remove_polisher()
        assert theme._polisher is None
        theme._remove_polisher()  # idempotent
        apply_theme(app)  # a later apply_theme installs it again
        assert theme._polisher is not None
        print("ok")
        """
    )
    result = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip().endswith("ok")


def test_demo_exits_cleanly():
    script = textwrap.dedent(
        f"""
        import os, sys
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        sys.path.insert(0, {str(REPO)!r})
        from PyQt6.QtCore import QTimer
        from PyQt6.QtWidgets import QApplication
        from qt_ui_kit import apply_theme
        from qt_ui_kit.demo import build_demo
        app = QApplication(sys.argv)
        apply_theme(app)
        window = build_demo()
        window.show()
        tabs = window.notebook
        for i in range(tabs.count()):
            tabs.setCurrentIndex(i)
            app.processEvents()
        QTimer.singleShot(200, app.quit)
        app.exec()
        """
    )
    for _ in range(3):
        result = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, timeout=60)
        assert result.returncode == 0, f"exit code {result.returncode}: {result.stderr[-500:]}"
