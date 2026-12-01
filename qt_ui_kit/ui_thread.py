"""Run code on the GUI thread from anywhere (Qt counterpart of Tk's `root.after`).

Qt widgets must only be touched from the thread that owns the QApplication.
`call_in_ui` queues a callable onto that thread from any thread; `call_later`
runs one after a delay.
"""

from __future__ import annotations

import functools
import logging
import threading
from typing import Any, Callable

from PyQt6.QtCore import QCoreApplication, QObject, QThread, QTimer, pyqtSignal, pyqtSlot

logger = logging.getLogger(__name__)


class _Invoker(QObject):
    """Lives in the GUI thread; queued signal delivery hops callables onto it."""

    call = pyqtSignal(object)

    def __init__(self) -> None:
        super().__init__()
        self.call.connect(self._run)

    @pyqtSlot(object)
    def _run(self, fn: Callable[[], Any]) -> None:
        _safe_call(fn)


def _safe_call(fn: Callable[[], Any]) -> None:
    try:
        fn()
    except Exception:
        # An exception escaping a PyQt slot aborts the process: log it instead.
        logger.exception("Error in UI callback %r", fn)


_invoker: _Invoker | None = None
_invoker_lock = threading.Lock()


def _app() -> QCoreApplication:
    app = QCoreApplication.instance()
    if app is None:
        raise RuntimeError("No QApplication: create it before calling call_in_ui/call_later")
    return app


def _get_invoker() -> _Invoker:
    global _invoker
    with _invoker_lock:
        if _invoker is None:
            invoker = _Invoker()
            invoker.moveToThread(_app().thread())
            _invoker = invoker
        return _invoker


def is_ui_thread() -> bool:
    """True when called from the thread that owns the QApplication."""
    return QThread.currentThread() == _app().thread()


def call_in_ui(fn: Callable[..., Any], *args: Any, **kwargs: Any) -> None:
    """Queue `fn(*args, **kwargs)` to run on the GUI thread, from any thread.

    Always asynchronous, like `root.after(0, ...)`: the call runs on the next
    event-loop iteration, even when made from the GUI thread itself.
    Exceptions raised by `fn` are logged, not propagated.
    """
    _get_invoker().call.emit(functools.partial(fn, *args, **kwargs))


def call_later(ms: int, fn: Callable[..., Any], *args: Any, **kwargs: Any) -> QTimer | None:
    """Run `fn(*args, **kwargs)` on the GUI thread after `ms` milliseconds.

    From the GUI thread, returns the single-shot QTimer (call `.stop()` to
    cancel, like `after_cancel`). From another thread the timer is created on
    the GUI thread and None is returned.
    """
    if not is_ui_thread():
        call_in_ui(call_later, ms, fn, *args, **kwargs)
        return None

    invoker = _get_invoker()
    timer = QTimer(invoker)
    timer.setSingleShot(True)

    def fire() -> None:
        timer.deleteLater()
        _safe_call(functools.partial(fn, *args, **kwargs))

    timer.timeout.connect(fire)
    timer.start(max(0, int(ms)))
    return timer
