"""Global hotkey on Windows via RegisterHotKey.

RegisterHotKey delivers WM_HOTKEY to the *message loop of the thread* that
registered it. Qt runs its own loop that we can't hook into without native
event filtering - so a dedicated thread with a minimal GetMessage loop runs
here instead. The jump back to the UI thread happens via a Qt signal
(automatically as a QueuedConnection).

This approach needs no special privileges and works without admin rights -
unlike a global keyboard hook.
"""

from __future__ import annotations

import ctypes
import logging
import threading
from ctypes import wintypes
from typing import Callable

from PySide6.QtCore import QCoreApplication, QObject, Signal

from quickocr.platform.base import Hotkey, HotkeyError
from quickocr.platform.windows.keycodes import to_win32

log = logging.getLogger(__name__)

WM_HOTKEY = 0x0312
WM_QUIT = 0x0012
#: Custom message used to cleanly wake and stop the thread.
WM_APP_STOP = 0x8001

_HOTKEY_ID = 1


class WindowsHotkeyBackend(QObject):
    """Registers exactly one combination; `triggered` fires on the UI thread."""

    triggered = Signal()
    registration_failed = Signal(str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._thread: threading.Thread | None = None
        self._thread_id: int | None = None
        self._ready = threading.Event()
        self._error: str | None = None
        self._hotkey: Hotkey | None = None
        self._callback: Callable[[], None] | None = None
        # ctypes.windll.user32 does NOT capture GetLastError() automatically -
        # without use_last_error=True, ctypes.get_last_error() always returns
        # 0 regardless of what RegisterHotKey actually reports.
        # use_last_error=True is needed so the error message below names the
        # real cause.
        self._user32 = ctypes.WinDLL("user32", use_last_error=True)

    # ------------------------------------------------------------------- API

    def set_callback(self, callback: Callable[[], None]) -> None:
        self._callback = callback
        self.triggered.connect(callback)

    def register(self, hotkey: Hotkey) -> None:
        """Register a combination. Any previous one is released first."""
        modifiers, vk = to_win32(hotkey)  # raises early on a nonsensical combination

        self.unregister()
        self._hotkey = hotkey
        self._error = None
        self._ready.clear()

        self._thread = threading.Thread(
            target=self._run,
            args=(modifiers, vk),
            name="quickocr-hotkey",
            daemon=True,
        )
        self._thread.start()

        if not self._ready.wait(timeout=3.0):
            raise HotkeyError(self.tr("Hotkey-Thread ist nicht gestartet"))
        if self._error:
            raise HotkeyError(self._error)

        log.info("Hotkey registered: %s", hotkey)

    def unregister(self) -> None:
        if self._thread is None:
            return
        if self._thread_id is not None:
            self._user32.PostThreadMessageW(self._thread_id, WM_APP_STOP, 0, 0)
        self._thread.join(timeout=2.0)
        self._thread = None
        self._thread_id = None

    # -------------------------------------------------------------- Thread

    def _run(self, modifiers: int, vk: int) -> None:
        self._thread_id = ctypes.windll.kernel32.GetCurrentThreadId()

        if not self._user32.RegisterHotKey(None, _HOTKEY_ID, modifiers, vk):
            code = ctypes.get_last_error()
            self._error = self._explain(code)
            self._ready.set()
            return

        self._ready.set()
        msg = wintypes.MSG()
        try:
            while True:
                got = self._user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
                if got in (0, -1):  # WM_QUIT or error
                    break
                if msg.message == WM_APP_STOP:
                    break
                if msg.message == WM_HOTKEY and msg.wParam == _HOTKEY_ID:
                    self.triggered.emit()
        finally:
            self._user32.UnregisterHotKey(None, _HOTKEY_ID)
            log.debug("Hotkey released")

    @staticmethod
    def _explain(code: int) -> str:
        if code == 1409:  # ERROR_HOTKEY_ALREADY_REGISTERED
            return QCoreApplication.translate(
                "WindowsHotkeyBackend",
                "Diese Tastenkombination ist bereits von einem anderen Programm "
                "belegt. Waehle in den Einstellungen eine andere.",
            )
        return QCoreApplication.translate(
            "WindowsHotkeyBackend", "Der Hotkey konnte nicht registriert werden (Windows-Fehler {0})."
        ).format(code)
