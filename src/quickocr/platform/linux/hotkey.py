"""Globaler Hotkey unter Linux via X11s ``XGrabKey``.

Nur X11 - siehe `platform.linux.session` fuer die Begruendung, warum Wayland
hier bewusst nicht unterstuetzt wird.

``XGrabKey`` vergleicht die Modifier-Maske eines Tastendrucks exakt. Ist
NumLock oder CapsLock aktiv, traegt jeder Tastendruck ein zusaetzliches Bit,
das mit der gewuenschten Kombination nichts zu tun hat - ohne Gegenmassnahme
wuerde der Hotkey bei aktivem NumLock einfach nicht ausloesen. Deshalb wird
fuer alle vier Kombinationen aus (CapsLock an/aus) x (NumLock an/aus) ein
eigener Grab registriert; welches X11-Modifier-Bit tatsaechlich NumLock ist,
wird dafuer zur Laufzeit aus der Modifier-Zuordnung des Servers gelesen (es
ist nicht auf allen Systemen dasselbe Bit).

Wie unter Windows laeuft ein eigener Thread mit einer eigenen X11-Verbindung:
``XGrabKey`` liefert Ereignisse ueber die Verbindung, die den Grab angelegt
hat, und Qt betreibt keine X11-Eventloop, in die sich das einklinken liesse.
"""

from __future__ import annotations

import logging
import select
import threading
from typing import Callable

from PySide6.QtCore import QObject, Signal

from quickocr.platform.base import Hotkey, HotkeyError
from quickocr.platform.linux.keycodes import keysym_for, to_x11
from quickocr.platform.linux.session import WAYLAND_EXPLANATION, is_wayland

log = logging.getLogger(__name__)

_POLL_INTERVAL = 0.3  # Sekunden - wie zuegig `unregister()` reagiert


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
            raise HotkeyError(WAYLAND_EXPLANATION)

        base_mask, key_name = to_x11(hotkey)  # wirft frueh bei unsinniger Kombination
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
            raise HotkeyError("Hotkey-Thread ist nicht gestartet")
        if self._error:
            raise HotkeyError(self._error)

        log.info("Hotkey registriert: %s", hotkey)

    def unregister(self) -> None:
        if self._thread is None:
            return
        self._stop.set()
        self._thread.join(timeout=2.0)
        self._thread = None

    # ---------------------------------------------------------------- Thread

    def _run(self, base_mask: int, key_name: str) -> None:
        try:
            from Xlib import X
            from Xlib.display import Display
            from Xlib.error import DisplayConnectionError
        except ImportError as exc:
            self._error = f"python-xlib ist nicht installiert: {exc}"
            self._ready.set()
            return

        try:
            display = Display()
        except DisplayConnectionError as exc:
            self._error = (
                f"Keine Verbindung zum X-Server: {exc}. {WAYLAND_EXPLANATION}"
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
            raise HotkeyError(f"Keine Taste fuer {key_name!r} auf diesem Layout")

        root = display.screen().root
        # `select()` fuer diese Events noetig, sonst reicht der Server sie
        # nicht an die Verbindung weiter - unabhaengig vom Grab selbst.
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
                except Exception:  # pragma: no cover - bestmoegliches Aufraeumen
                    pass
            display.sync()
            raise HotkeyError(
                "Diese Tastenkombination ist bereits von einem anderen Programm "
                f"belegt oder nicht greifbar ({exc})."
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
            log.debug("Hotkey freigegeben")

    @staticmethod
    def _find_num_lock_mask(display, X) -> int | None:
        """Welches Modifier-Bit NumLock ist, unterscheidet sich je System -
        das muss aus der aktuellen Modifier-Zuordnung des Servers gelesen werden."""
        try:
            from Xlib import XK

            num_lock_keysym = XK.string_to_keysym("Num_Lock")
            num_lock_keycode = display.keysym_to_keycode(num_lock_keysym)
            if num_lock_keycode == 0:
                return None

            mapping = display.get_modifier_mapping()
            # mapping[i] enthaelt die Keycodes fuer Modifier-Bit i (Shift=0,
            # Lock=1, Control=2, Mod1..Mod5=3..7).
            for index, keycodes in enumerate(mapping):
                if num_lock_keycode in keycodes:
                    return 1 << index
        except Exception as exc:  # pragma: no cover - Systemabhaengig
            log.debug("NumLock-Bit nicht ermittelbar: %s", exc)
        return None
