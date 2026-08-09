"""Auswahl der Plattform-Implementierungen zur Laufzeit.

Die Importe stehen absichtlich in den Funktionen: `platform.windows` importiert
`winreg` und `mss`, `platform.macos` importiert pyobjc, `platform.linux`
importiert `Xlib` - jedes davon existiert nur auf seiner eigenen Plattform. Ein
Import auf Modulebene wuerde die Anwendung schon beim Start zerlegen.
"""

from __future__ import annotations

import logging
import sys

log = logging.getLogger(__name__)

IS_WINDOWS = sys.platform == "win32"
IS_MACOS = sys.platform == "darwin"
IS_LINUX = sys.platform.startswith("linux")


class UnsupportedPlatformError(RuntimeError):
    pass


def _unsupported(component: str) -> UnsupportedPlatformError:
    return UnsupportedPlatformError(
        f"{component} ist auf dieser Plattform ({sys.platform}) nicht verfuegbar. "
        f"QuickOCR unterstuetzt Windows, macOS und Linux (X11)."
    )


def create_hotkey_backend():
    if IS_WINDOWS:
        from quickocr.platform.windows.hotkey import WindowsHotkeyBackend

        return WindowsHotkeyBackend()
    if IS_MACOS:
        from quickocr.platform.macos.hotkey import MacHotkeyBackend

        return MacHotkeyBackend()
    if IS_LINUX:
        from quickocr.platform.linux.hotkey import LinuxHotkeyBackend

        return LinuxHotkeyBackend()
    raise _unsupported("Globale Hotkeys")


def create_screen_capture():
    if IS_WINDOWS:
        from quickocr.platform.windows.capture import WindowsScreenCapture

        return WindowsScreenCapture()
    if IS_MACOS:
        from quickocr.platform.macos.capture import MacScreenCapture

        return MacScreenCapture()
    if IS_LINUX:
        from quickocr.platform.linux.capture import LinuxScreenCapture

        return LinuxScreenCapture()
    raise _unsupported("Bildschirmaufnahme")


def create_permissions():
    if IS_WINDOWS:
        from quickocr.platform.windows.permissions import WindowsPermissions

        return WindowsPermissions()
    if IS_MACOS:
        from quickocr.platform.macos.permissions import MacPermissions

        return MacPermissions()
    if IS_LINUX:
        from quickocr.platform.linux.permissions import LinuxPermissions

        return LinuxPermissions()
    raise _unsupported("Berechtigungspruefung")


def create_autostart():
    if IS_WINDOWS:
        from quickocr.platform.windows.autostart import WindowsAutostart

        return WindowsAutostart()
    if IS_MACOS:
        from quickocr.platform.macos.autostart import MacAutostart

        return MacAutostart()
    if IS_LINUX:
        from quickocr.platform.linux.autostart import LinuxAutostart

        return LinuxAutostart()
    raise _unsupported("Autostart")


def prepare_process() -> None:
    """Alles, was vor dem Anlegen der QApplication passieren muss."""
    if IS_WINDOWS:
        from quickocr.platform.windows.dpi import enable_dpi_awareness

        enable_dpi_awareness()
    # Linux/X11 braucht hier nichts: es gibt kein Per-Monitor-DPI-Awareness-
    # Konzept wie unter Windows, das vor der QApplication gesetzt werden
    # muesste - Qt liest die X11-Skalierung selbst beim Start.
