"""Platform abstraction: protocols plus the platform-neutral hotkey notation.

The concrete implementations live in `platform.windows`, `platform.macos`,
and `platform.linux`; `platform.factory` picks one at runtime. Everything
above this layer only knows the protocols defined here.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

import numpy as np
from PySide6.QtCore import QCoreApplication

from quickocr.core.geometry import ScreenInfo

# `QCoreApplication.translate("Hotkey", "...")` instead of a custom tr()
# wrapper: `pyside6-lupdate` extracts translations by scanning the source
# code for text patterns, not by executing it. Both the context and the
# source text need to be literals directly in a recognized call
# (`translate("Context", "Text")`, `tr("Text")`, `QT_TRANSLATE_NOOP("Context",
# "Text")`) - a variable as context, or a call that just forwards the text,
# won't be found. That's why ``"Hotkey"`` appears as a literal multiple times
# below instead of living in one constant.

#: Canonical modifier order - keeps the resulting strings stable and comparable.
MODIFIER_ORDER = ("Ctrl", "Alt", "Shift", "Cmd")

_MODIFIER_ALIASES = {
    "ctrl": "Ctrl",
    "control": "Ctrl",
    "alt": "Alt",
    "option": "Alt",
    "opt": "Alt",
    "shift": "Shift",
    "cmd": "Cmd",
    "command": "Cmd",
    "meta": "Cmd",
    "super": "Cmd",
    "win": "Cmd",
}


class HotkeyError(ValueError):
    """Hotkey string is syntactically invalid or could not be registered."""


@dataclass(frozen=True)
class Hotkey:
    """A keyboard shortcut, independent of the platform API."""

    modifiers: frozenset[str]
    key: str

    def __str__(self) -> str:
        parts = [m for m in MODIFIER_ORDER if m in self.modifiers]
        parts.append(self.key)
        return "+".join(parts)

    @property
    def display(self) -> str:
        """Human-readable form - with the usual symbols on macOS."""
        import sys

        if sys.platform != "darwin":
            return str(self)
        symbols = {"Ctrl": "⌃", "Alt": "⌥", "Shift": "⇧", "Cmd": "⌘"}
        return "".join(symbols[m] for m in MODIFIER_ORDER if m in self.modifiers) + self.key

    @staticmethod
    def parse(text: str) -> "Hotkey":
        if not text or not text.strip():
            raise HotkeyError(QCoreApplication.translate("Hotkey", "Leere Tastenkombination"))

        raw = [p.strip() for p in text.replace("-", "+").split("+") if p.strip()]
        if not raw:
            raise HotkeyError(
                QCoreApplication.translate("Hotkey", "Ungueltige Tastenkombination: {0}").format(
                    repr(text)
                )
            )

        modifiers: set[str] = set()
        key: str | None = None
        for part in raw:
            canonical = _MODIFIER_ALIASES.get(part.lower())
            if canonical:
                modifiers.add(canonical)
            elif key is None:
                key = part.upper() if len(part) == 1 else part.capitalize()
            else:
                raise HotkeyError(
                    QCoreApplication.translate("Hotkey", "Mehr als eine Haupttaste in {0}").format(
                        repr(text)
                    )
                )

        if key is None:
            raise HotkeyError(
                QCoreApplication.translate("Hotkey", "Keine Haupttaste in {0}").format(repr(text))
            )
        if not modifiers:
            # Without a modifier, the combination would intercept every
            # press of that key system-wide - nobody wants that.
            raise HotkeyError(
                QCoreApplication.translate(
                    "Hotkey", "Die Tastenkombination braucht mindestens einen Modifier"
                )
            )

        return Hotkey(modifiers=frozenset(modifiers), key=key)


@runtime_checkable
class HotkeyBackend(Protocol):
    """Registers a system-wide keyboard shortcut."""

    def register(self, hotkey: Hotkey) -> None: ...

    def unregister(self) -> None: ...

    def set_callback(self, callback) -> None: ...


@dataclass
class CapturedScreen:
    """A monitor together with its captured pixel buffer (BGR)."""

    screen: ScreenInfo
    image: np.ndarray


@runtime_checkable
class ScreenCapture(Protocol):
    """Captures all monitors - one buffer per monitor.

    Deliberately no single buffer for the whole virtual desktop: with mixed
    DPI there is no shared pixel grid the monitors could sit on without
    distortion.
    """

    def capture_all(self, screens: list[ScreenInfo]) -> list[CapturedScreen]: ...


@runtime_checkable
class PermissionChecker(Protocol):
    """Checks the OS permissions QuickOCR needs."""

    def check_screen_capture(self) -> bool: ...

    def request_screen_capture(self) -> None: ...

    def check_accessibility(self) -> bool: ...

    def open_settings(self, kind: str) -> None: ...

    def explain(self, kind: str) -> str: ...


@runtime_checkable
class AutostartManager(Protocol):
    """Toggle launching at login."""

    def is_enabled(self) -> bool: ...

    def enable(self) -> None: ...

    def disable(self) -> None: ...
