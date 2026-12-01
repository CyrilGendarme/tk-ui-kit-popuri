"""Import isolation (no numpy / tkinter needed) and tk_ui_kit no-regression."""

from __future__ import annotations

import os
import subprocess
import sys
import textwrap

import pytest

from .conftest import REPO_ROOT

_BLOCK = textwrap.dedent(
    """
    import sys
    for name in ("numpy", "soundfile", "sounddevice", "tkinter", "_tkinter"):
        sys.modules[name] = None  # any import of these now raises ImportError
    sys.path.insert(0, {root!r})
    """
)


def _run(code: str) -> subprocess.CompletedProcess:
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
    script = _BLOCK.format(root=str(REPO_ROOT)) + textwrap.dedent(code)
    return subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, env=env, timeout=60)


def test_import_without_numpy_or_tkinter():
    result = _run(
        """
        import qt_ui_kit, qt_ui_kit.demo
        assert "tk_ui_kit" not in sys.modules
        print("ok", len(qt_ui_kit.__all__))
        """
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("ok")


def test_audio_player_builds_without_numpy():
    result = _run(
        """
        from PyQt6.QtWidgets import QApplication
        import qt_ui_kit
        app = QApplication([])
        qt_ui_kit.apply_theme(app)
        player = qt_ui_kit.AudioPreviewPlayer()
        player.show()
        app.processEvents()
        assert not player.available
        assert not player.play_btn.isEnabled() and not player.seek_slider.isEnabled()
        assert "numpy" in player.status and player.status_label.property("role") == "dim"
        assert player.load_audio("x.wav") is False
        try:
            player.play()
        except RuntimeError:
            pass
        else:
            raise AssertionError("play() should raise without a backend")
        player.close()
        print("ok")
        """
    )
    assert result.returncode == 0, result.stderr
    assert "ok" in result.stdout


def test_tk_ui_kit_still_imports():
    pytest.importorskip("tkinter")
    env = dict(os.environ)
    script = (
        f"import sys; sys.path.insert(0, {str(REPO_ROOT)!r}); import tk_ui_kit; "
        "print(sorted(tk_ui_kit.__all__))"
    )
    result = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, env=env, timeout=60)
    assert result.returncode == 0, result.stderr
    assert "TracksList" in result.stdout and "AppShell" in result.stdout
