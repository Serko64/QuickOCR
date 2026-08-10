"""Detecting the running session type.

Everything in `platform.linux` assumes X11. Wayland compositors deliberately
don't offer applications a general interface for system-wide hotkeys or
direct pixel access to the screen - that's part of Wayland's security model,
not a missing feature. Under pure Wayland (without XWayland), the X11
connection fails outright; under XWayland it would connect, but hotkeys and
capture would only see the XWayland portion of the screen - which is why
this is checked proactively instead of relying on a late, confusing failure.
"""

from __future__ import annotations

import os

from PySide6.QtCore import QCoreApplication


def is_wayland() -> bool:
    if os.environ.get("WAYLAND_DISPLAY"):
        return True
    return os.environ.get("XDG_SESSION_TYPE", "").lower() == "wayland"


def wayland_explanation() -> str:
    """Translated explanation of why a feature is missing under Wayland.

    A function rather than a module constant, so the translation is resolved
    fresh on every call - a constant evaluated at import time would freeze
    it at whatever language was active at startup.
    """
    return QCoreApplication.translate(
        "Session",
        "Diese Funktion braucht X11. Unter Wayland gibt es dafuer keine "
        "allgemeine Schnittstelle, die eine gewoehnliche Anwendung nutzen "
        "koennte - das ist eine bewusste Design-Entscheidung von Wayland, keine "
        "fehlende Funktion von QuickOCR.\n\n"
        "Falls verfuegbar, in den Anmeldeoptionen deines Login-Managers eine "
        "Sitzung mit \"X11\" oder \"Xorg\" im Namen waehlen (nicht \"Wayland\").",
    )
