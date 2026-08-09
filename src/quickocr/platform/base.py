"""Plattform-Abstraktion: Protokolle plus die plattformneutrale Hotkey-Notation.

Die konkreten Implementierungen liegen in `platform.windows` bzw.
`platform.macos`; `platform.factory` waehlt zur Laufzeit aus. Alles oberhalb
dieser Schicht kennt nur die hier definierten Protokolle.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

import numpy as np

from quickocr.core.geometry import ScreenInfo

#: Kanonische Reihenfolge der Modifier - sorgt fuer stabile, vergleichbare Strings.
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
    """Hotkey-String ist syntaktisch falsch oder nicht registrierbar."""


@dataclass(frozen=True)
class Hotkey:
    """Eine Tastenkombination, unabhaengig von der Plattform-API."""

    modifiers: frozenset[str]
    key: str

    def __str__(self) -> str:
        parts = [m for m in MODIFIER_ORDER if m in self.modifiers]
        parts.append(self.key)
        return "+".join(parts)

    @property
    def display(self) -> str:
        """Menschenlesbare Form - auf macOS mit den ueblichen Symbolen."""
        import sys

        if sys.platform != "darwin":
            return str(self)
        symbols = {"Ctrl": "⌃", "Alt": "⌥", "Shift": "⇧", "Cmd": "⌘"}
        return "".join(symbols[m] for m in MODIFIER_ORDER if m in self.modifiers) + self.key

    @staticmethod
    def parse(text: str) -> "Hotkey":
        if not text or not text.strip():
            raise HotkeyError("Leere Tastenkombination")

        raw = [p.strip() for p in text.replace("-", "+").split("+") if p.strip()]
        if not raw:
            raise HotkeyError(f"Ungueltige Tastenkombination: {text!r}")

        modifiers: set[str] = set()
        key: str | None = None
        for part in raw:
            canonical = _MODIFIER_ALIASES.get(part.lower())
            if canonical:
                modifiers.add(canonical)
            elif key is None:
                key = part.upper() if len(part) == 1 else part.capitalize()
            else:
                raise HotkeyError(f"Mehr als eine Haupttaste in {text!r}")

        if key is None:
            raise HotkeyError(f"Keine Haupttaste in {text!r}")
        if not modifiers:
            # Ohne Modifier wuerde die Kombination systemweit jede Eingabe
            # dieser Taste abfangen - das will niemand.
            raise HotkeyError("Die Tastenkombination braucht mindestens einen Modifier")

        return Hotkey(modifiers=frozenset(modifiers), key=key)


@runtime_checkable
class HotkeyBackend(Protocol):
    """Registriert eine systemweite Tastenkombination."""

    def register(self, hotkey: Hotkey) -> None: ...

    def unregister(self) -> None: ...

    def set_callback(self, callback) -> None: ...


@dataclass
class CapturedScreen:
    """Ein Monitor samt seinem aufgenommenen Pixelbuffer (BGR)."""

    screen: ScreenInfo
    image: np.ndarray


@runtime_checkable
class ScreenCapture(Protocol):
    """Nimmt alle Monitore auf - pro Monitor ein eigener Buffer.

    Bewusst kein einzelner Buffer fuer den gesamten virtuellen Desktop: bei
    gemischtem DPI gibt es kein gemeinsames Pixelraster, in dem die Monitore
    verzerrungsfrei nebeneinander liegen wuerden.
    """

    def capture_all(self, screens: list[ScreenInfo]) -> list[CapturedScreen]: ...


@runtime_checkable
class PermissionChecker(Protocol):
    """Prueft die Betriebssystem-Berechtigungen, die QuickOCR braucht."""

    def check_screen_capture(self) -> bool: ...

    def request_screen_capture(self) -> None: ...

    def check_accessibility(self) -> bool: ...

    def open_settings(self, kind: str) -> None: ...

    def explain(self, kind: str) -> str: ...


@runtime_checkable
class AutostartManager(Protocol):
    """Start beim Anmelden ein-/ausschalten."""

    def is_enabled(self) -> bool: ...

    def enable(self) -> None: ...

    def disable(self) -> None: ...
