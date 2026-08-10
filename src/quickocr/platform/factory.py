"""Runtime selection of the platform implementations.

Imports are deliberately inside the functions: `platform.windows` imports
`winreg` and `mss`, `platform.macos` imports pyobjc, `platform.linux` imports
`Xlib` - each of those only exists on its own platform. A module-level import
would break the app right at startup.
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
        f"{component} is not available on this platform ({sys.platform}). "
        f"QuickOCR supports Windows, macOS, and Linux (X11)."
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
    raise _unsupported("Global hotkeys")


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
    raise _unsupported("Screen capture")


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
    raise _unsupported("Permission checking")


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
    """Everything that must happen before the QApplication is created."""
    if IS_WINDOWS:
        from quickocr.platform.windows.dpi import enable_dpi_awareness

        enable_dpi_awareness()
    # Linux/X11 needs nothing here: there's no per-monitor DPI awareness
    # concept like on Windows that would need to be set before the
    # QApplication - Qt reads the X11 scaling itself at startup.
