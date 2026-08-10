"""Autostart on Linux via XDG Autostart.

A ``.desktop`` file under ``~/.config/autostart/`` is read at login by every
common desktop environment (GNOME, KDE, XFCE, Cinnamon, MATE, ...) - the only
approach that works without desktop-specific code.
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
        log.info("Autostart enabled: %s", path)

    def disable(self) -> None:
        path = _autostart_dir() / _DESKTOP_FILE_NAME
        path.unlink(missing_ok=True)
        log.info("Autostart disabled")
