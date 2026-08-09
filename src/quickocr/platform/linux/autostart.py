"""Autostart unter Linux via XDG Autostart.

Eine ``.desktop``-Datei in ``~/.config/autostart/`` wird von allen gaengigen
Desktop-Umgebungen (GNOME, KDE, XFCE, Cinnamon, MATE, ...) beim Anmelden
gelesen - das ist der einzige Weg, der ohne Desktop-spezifischen Code
auskommt.
"""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

log = logging.getLogger(__name__)

_DESKTOP_FILE_NAME = "quickocr.desktop"


def _autostart_dir() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "autostart"


def _exec_command() -> str:
    if getattr(sys, "frozen", False):
        return str(Path(sys.executable).resolve())
    return f"{sys.executable} -m quickocr"


class LinuxAutostart:
    def is_enabled(self) -> bool:
        return (_autostart_dir() / _DESKTOP_FILE_NAME).exists()

    def enable(self) -> None:
        path = _autostart_dir() / _DESKTOP_FILE_NAME
        path.parent.mkdir(parents=True, exist_ok=True)
        content = (
            "[Desktop Entry]\n"
            "Type=Application\n"
            "Name=QuickOCR\n"
            "Comment=Lokale Bildschirm-OCR\n"
            f"Exec={_exec_command()}\n"
            "Terminal=false\n"
            "X-GNOME-Autostart-enabled=true\n"
        )
        path.write_text(content, encoding="utf-8")
        log.info("Autostart aktiviert: %s", path)

    def disable(self) -> None:
        path = _autostart_dir() / _DESKTOP_FILE_NAME
        path.unlink(missing_ok=True)
        log.info("Autostart deaktiviert")
