"""Autostart unter Windows via HKCU\\...\\Run.

Bewusst HKCU und nicht HKLM: der Eintrag gilt nur fuer den angemeldeten
Benutzer und braucht dadurch keine Administratorrechte.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

log = logging.getLogger(__name__)

_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
_VALUE_NAME = "QuickOCR"


def _command() -> str:
    """Startbefehl - unterscheidet zwischen PyInstaller-Build und Quellstart."""
    if getattr(sys, "frozen", False):
        return f'"{Path(sys.executable).resolve()}"'
    # Im Entwicklungsmodus pythonw.exe verwenden, damit kein Konsolenfenster aufgeht.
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
            log.warning("Autostart-Status nicht lesbar: %s", exc)
            return False

    def enable(self) -> None:
        import winreg

        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, _VALUE_NAME, 0, winreg.REG_SZ, _command())
        log.info("Autostart aktiviert: %s", _command())

    def disable(self) -> None:
        import winreg

        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE
            ) as key:
                winreg.DeleteValue(key, _VALUE_NAME)
            log.info("Autostart deaktiviert")
        except FileNotFoundError:
            pass
