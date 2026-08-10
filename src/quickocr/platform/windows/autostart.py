"""Autostart on Windows via HKCU\\...\\Run.

Deliberately HKCU, not HKLM: the entry only applies to the logged-in user and
therefore needs no administrator rights.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

log = logging.getLogger(__name__)

_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
_VALUE_NAME = "QuickOCR"


def _command() -> str:
    """Startup command - distinguishes a PyInstaller build from running from source."""
    if getattr(sys, "frozen", False):
        return f'"{Path(sys.executable).resolve()}"'
    # In development mode, use pythonw.exe so no console window pops up.
    interpreter = Path(sys.executable)
    windowed = interpreter.with_name("pythonw.exe")
    exe = windowed if windowed.exists() else interpreter
    return f'"{exe}" -m quickocr'


class WindowsAutostart:
    def is_enabled(self) -> bool:
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY) as key:
                winreg.QueryValueEx(key, _VALUE_NAME)
                return True
        except FileNotFoundError:
            return False
        except OSError as exc:
            log.warning("Could not read autostart status: %s", exc)
            return False

    def enable(self) -> None:
        import winreg

        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, _VALUE_NAME, 0, winreg.REG_SZ, _command())
        log.info("Autostart enabled: %s", _command())

    def disable(self) -> None:
        import winreg

        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE
            ) as key:
                winreg.DeleteValue(key, _VALUE_NAME)
            log.info("Autostart disabled")
        except FileNotFoundError:
            pass
