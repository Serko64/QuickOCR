"""Global hotkey on Linux via X11's ``XGrabKey``.

X11 only - see `platform.linux.session` for why Wayland is deliberately not
supported here.

``XGrabKey`` compares a keypress's modifier mask exactly. If NumLock or
CapsLock is active, every keypress carries an extra bit that has nothing to
do with the desired combination - without a workaround, the hotkey simply
wouldn't fire while NumLock is on. That's why a separate grab is registered
for all four combinations of (CapsLock on/off) x (NumLock on/off); which
X11 modifier bit is actually NumLock is read at runtime from the server's
modifier mapping (it's not the same bit on every system).

As on Windows, a dedicated thread runs with its own X11 connection:
``XGrabKey`` delivers events over the connection that created the grab, and
Qt doesn't run an X11 event loop to hook into.
"""

from __future__ import annotations

import logging
import select
import threading
from typing import Callable

from PySide6.QtCore import QCoreApplication, QObject, Signal

from quickocr.platform.base import Hotkey, HotkeyError
from quickocr.platform.linux.keycodes import keysym_for, to_x11
from quickocr.platform.linux.session import is_wayland, wayland_explanation

log = logging.getLogger(__name__)

_POLL_INTERVAL = 0.3  # seconds - how quickly `unregister()` reacts


class LinuxHotkeyBackend(QObject):
    triggered = Signal()
    registration_failed = Signal(str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._ready = threading.Event()
        self._error: str | None = None
        self._callback: Callable[[], None] | None = None

    def set_callback(self, callback: Callable[[], None]) -> None:
        self._callback = callback
        self.triggered.connect(callback)

    def register(self, hotkey: Hotkey) -> None:
        if is_wayland():
            raise HotkeyError(wayland_explanation())

        base_mask, key_name = to_x11(hotkey)  # raises early on a nonsensical combination
        self.unregister()

        self._stop.clear()
        self._error = None
        self._ready.clear()

        self._thread = threading.Thread(
            target=self._run,
            args=(base_mask, key_name),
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
        self._stop.set()
        self._thread.join(timeout=2.0)
        self._thread = None

    # -------------------------------------------------------------------- Thread

    def _run(self, base_mask: int, key_name: str) -> None:
        try:
            from Xlib import X
            from Xlib.display import Display
            from Xlib.error import DisplayConnectionError
        except ImportError as exc:
            self._error = QCoreApplication.translate(
                "Hotkey", "python-xlib ist nicht installiert: {0}"
            ).format(exc)
            self._ready.set()
            return

        try:
            display = Display()
        except DisplayConnectionError as exc:
            self._error = self.tr("Keine Verbindung zum X-Server: {0}. {1}").format(
                exc, wayland_explanation()
            )
            self._ready.set()
            return

        try:
            self._grab_and_listen(display, X, base_mask, key_name)
        except HotkeyError as exc:
            self._error = str(exc)
            self._ready.set()
        finally:
            display.close()

    def _grab_and_listen(self, display, X, base_mask: int, key_name: str) -> None:
        keysym = keysym_for(key_name)
        keycode = display.keysym_to_keycode(keysym)
        if keycode == 0:
            raise HotkeyError(self.tr("Keine Taste fuer {0} auf diesem Layout").format(repr(key_name)))

        root = display.screen().root
        # `select()` needs this for these events, otherwise the server won't
        # forward them to the connection - independent of the grab itself.
        root.change_attributes(event_mask=X.KeyPressMask)

        lock_mask = X.LockMask
        num_lock_mask = self._find_num_lock_mask(display, X)
        variants = {base_mask, base_mask | lock_mask}
        if num_lock_mask:
            variants |= {m | num_lock_mask for m in variants}

        grabbed: list[int] = []
        try:
            for mask in variants:
                root.grab_key(keycode, mask, True, X.GrabModeAsync, X.GrabModeAsync)
                grabbed.append(mask)
            display.sync()
        except Exception as exc:
            for mask in grabbed:
                try:
                    root.ungrab_key(keycode, mask)
                except Exception:  # pragma: no cover - best-effort cleanup
                    pass
            display.sync()
            raise HotkeyError(
                self.tr(
                    "Diese Tastenkombination ist bereits von einem anderen Programm "
                    "belegt oder nicht greifbar ({0})."
                ).format(exc)
            ) from exc

        ignore_bits = lock_mask | (num_lock_mask or 0)
        self._ready.set()

        try:
            fd = display.fileno()
            while not self._stop.is_set():
                ready, _, _ = select.select([fd], [], [], _POLL_INTERVAL)
                if not ready:
                    continue
                while display.pending_events():
                    event = display.next_event()
                    if (
                        event.type == X.KeyPress
                        and event.detail == keycode
                        and (event.state & ~ignore_bits) == base_mask
                    ):
                        self.triggered.emit()
        finally:
            for mask in grabbed:
                try:
                    root.ungrab_key(keycode, mask)
                except Exception:  # pragma: no cover
                    pass
            display.sync()
            log.debug("Hotkey released")

    @staticmethod
    def _find_num_lock_mask(display, X) -> int | None:
        """Which modifier bit is NumLock differs per system - it has to be
        read from the server's current modifier mapping."""
        try:
            from Xlib import XK

            num_lock_keysym = XK.string_to_keysym("Num_Lock")
            num_lock_keycode = display.keysym_to_keycode(num_lock_keysym)
            if num_lock_keycode == 0:
                return None

            mapping = display.get_modifier_mapping()
            # mapping[i] holds the key codes for modifier bit i (Shift=0,
            # Lock=1, Control=2, Mod1..Mod5=3..7).
            for index, keycodes in enumerate(mapping):
                if num_lock_keycode in keycodes:
                    return 1 << index
        except Exception as exc:  # pragma: no cover - system-dependent
            log.debug("Could not determine NumLock bit: %s", exc)
        return None
