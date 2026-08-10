"""Global hotkey on macOS.

The primary path is Carbon's ``RegisterEventHotKey``. It's the only public
API for system-wide hotkeys that **doesn't** require Accessibility
permission - so the user doesn't need to unlock anything for the hotkey to
work. The API is old but still supported and used by practically every
hotkey tool on the Mac.

pyobjc doesn't wrap Carbon, hence ctypes. The event handler is attached to
the application event target and served by the same run loop Qt uses - so
the callback already arrives on the main thread.

The fallback is a global ``NSEvent`` monitor. It needs Accessibility and is
only used when Carbon rejects the combination (typically because it's
already taken system-wide).
"""

from __future__ import annotations

import ctypes
import ctypes.util
import logging
from typing import Callable

from PySide6.QtCore import QObject, Signal

from quickocr.platform.base import Hotkey, HotkeyError
from quickocr.platform.macos.keycodes import to_carbon

log = logging.getLogger(__name__)

# Four-character codes from <HIToolbox/CarbonEvents.h>
_kEventClassKeyboard = 0x6B657962  # 'keyb'
_kEventHotKeyPressed = 5
_SIGNATURE = 0x514F4352  # 'QOCR'
_HOTKEY_ID = 1

_noErr = 0


class _EventTypeSpec(ctypes.Structure):
    _fields_ = [("eventClass", ctypes.c_uint32), ("eventKind", ctypes.c_uint32)]


class _EventHotKeyID(ctypes.Structure):
    _fields_ = [("signature", ctypes.c_uint32), ("id", ctypes.c_uint32)]


_HandlerProc = ctypes.CFUNCTYPE(
    ctypes.c_int32, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p
)


def _load_carbon():
    path = "/System/Library/Frameworks/Carbon.framework/Carbon"
    carbon = ctypes.cdll.LoadLibrary(path)
    carbon.RegisterEventHotKey.argtypes = [
        ctypes.c_uint32,
        ctypes.c_uint32,
        _EventHotKeyID,
        ctypes.c_void_p,
        ctypes.c_uint32,
        ctypes.POINTER(ctypes.c_void_p),
    ]
    carbon.RegisterEventHotKey.restype = ctypes.c_int32
    carbon.UnregisterEventHotKey.argtypes = [ctypes.c_void_p]
    carbon.UnregisterEventHotKey.restype = ctypes.c_int32
    carbon.GetApplicationEventTarget.restype = ctypes.c_void_p
    carbon.InstallEventHandler.argtypes = [
        ctypes.c_void_p,
        _HandlerProc,
        ctypes.c_uint32,
        ctypes.POINTER(_EventTypeSpec),
        ctypes.c_void_p,
        ctypes.POINTER(ctypes.c_void_p),
    ]
    carbon.InstallEventHandler.restype = ctypes.c_int32
    carbon.RemoveEventHandler.argtypes = [ctypes.c_void_p]
    carbon.RemoveEventHandler.restype = ctypes.c_int32
    return carbon


class MacHotkeyBackend(QObject):
    triggered = Signal()
    registration_failed = Signal(str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._carbon = None
        self._hotkey_ref = ctypes.c_void_p()
        self._handler_ref = ctypes.c_void_p()
        # Keep a reference to the trampoline callback: if it gets garbage
        # collected, Carbon jumps into freed memory.
        self._proc: _HandlerProc | None = None
        self._ns_monitor = None
        self._callback: Callable[[], None] | None = None
        self.uses_accessibility_fallback = False

    def set_callback(self, callback: Callable[[], None]) -> None:
        self._callback = callback
        self.triggered.connect(callback)

    # ------------------------------------------------------------------ Carbon

    def register(self, hotkey: Hotkey) -> None:
        modifiers, keycode = to_carbon(hotkey)
        self.unregister()

        try:
            self._register_carbon(modifiers, keycode)
            self.uses_accessibility_fallback = False
            log.info("Hotkey registered (Carbon): %s", hotkey)
            return
        except HotkeyError as exc:
            log.warning("Carbon registration failed (%s) - trying NSEvent", exc)

        self._register_nsevent(hotkey)
        self.uses_accessibility_fallback = True
        log.info("Hotkey registered (NSEvent fallback): %s", hotkey)

    def _register_carbon(self, modifiers: int, keycode: int) -> None:
        if self._carbon is None:
            self._carbon = _load_carbon()
        carbon = self._carbon

        def handler(_call_ref, _event, _user_data):
            self.triggered.emit()
            return _noErr

        self._proc = _HandlerProc(handler)
        spec = _EventTypeSpec(_kEventClassKeyboard, _kEventHotKeyPressed)

        status = carbon.InstallEventHandler(
            carbon.GetApplicationEventTarget(),
            self._proc,
            1,
            ctypes.byref(spec),
            None,
            ctypes.byref(self._handler_ref),
        )
        if status != _noErr:
            raise HotkeyError(self.tr("InstallEventHandler fehlgeschlagen (Status {0})").format(status))

        hotkey_id = _EventHotKeyID(_SIGNATURE, _HOTKEY_ID)
        status = carbon.RegisterEventHotKey(
            keycode,
            modifiers,
            hotkey_id,
            carbon.GetApplicationEventTarget(),
            0,
            ctypes.byref(self._hotkey_ref),
        )
        if status != _noErr:
            carbon.RemoveEventHandler(self._handler_ref)
            self._handler_ref = ctypes.c_void_p()
            self._proc = None
            raise HotkeyError(
                self.tr(
                    "Diese Tastenkombination ist bereits vom System oder einem "
                    "anderen Programm belegt (Status {0})."
                ).format(status)
            )

    # ---------------------------------------------------------------- NSEvent

    def _register_nsevent(self, hotkey: Hotkey) -> None:
        try:
            from AppKit import NSEvent, NSEventMaskKeyDown
        except ImportError as exc:  # pragma: no cover
            raise HotkeyError(self.tr("pyobjc (AppKit) fehlt: {0}").format(exc)) from exc

        _, keycode = to_carbon(hotkey)
        wanted = self._ns_modifier_mask(hotkey)

        def on_event(event) -> None:
            # NSEventModifierFlagDeviceIndependentFlagsMask
            flags = int(event.modifierFlags()) & 0xFFFF0000
            if event.keyCode() == keycode and flags == wanted:
                self.triggered.emit()

        self._ns_monitor = NSEvent.addGlobalMonitorForEventsMatchingMask_handler_(
            NSEventMaskKeyDown, on_event
        )
        if self._ns_monitor is None:
            raise HotkeyError(
                self.tr(
                    "Der Hotkey konnte nicht registriert werden. Erlaube QuickOCR "
                    "unter Systemeinstellungen > Datenschutz & Sicherheit > "
                    "Bedienungshilfen, Tastatureingaben mitzulesen."
                )
            )

    @staticmethod
    def _ns_modifier_mask(hotkey: Hotkey) -> int:
        # Constants from <AppKit/NSEvent.h>
        mapping = {
            "Shift": 1 << 17,
            "Ctrl": 1 << 18,
            "Alt": 1 << 19,
            "Cmd": 1 << 20,
        }
        mask = 0
        for modifier in hotkey.modifiers:
            mask |= mapping.get(modifier, 0)
        return mask

    # --------------------------------------------------------------- Teardown

    def unregister(self) -> None:
        if self._carbon is not None:
            if self._hotkey_ref:
                self._carbon.UnregisterEventHotKey(self._hotkey_ref)
                self._hotkey_ref = ctypes.c_void_p()
            if self._handler_ref:
                self._carbon.RemoveEventHandler(self._handler_ref)
                self._handler_ref = ctypes.c_void_p()
        self._proc = None

        if self._ns_monitor is not None:
            try:
                from AppKit import NSEvent

                NSEvent.removeMonitor_(self._ns_monitor)
            except Exception as exc:  # pragma: no cover
                log.warning("NSEvent monitor not removed: %s", exc)
            self._ns_monitor = None
