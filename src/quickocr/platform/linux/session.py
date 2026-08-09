"""Erkennung der laufenden Sitzungsart.

Alles in `platform.linux` setzt X11 voraus. Wayland-Kompositoren bieten
Anwendungen bewusst keine allgemeine Schnittstelle fuer systemweite Hotkeys
oder direkten Pixelzugriff auf den Bildschirm - das ist Teil von Waylands
Sicherheitsmodell, nicht eine fehlende Funktion. Unter reinem Wayland (ohne
XWayland) schlaegt die X11-Verbindung ohnehin fehl; unter XWayland liesse sich
zwar verbinden, aber Hotkeys und Aufnahme wuerden nur den XWayland-Anteil des
Bildschirms sehen - deshalb wird hier aktiv geprueft statt sich auf einen
spaeten, verwirrenden Fehlschlag zu verlassen.
"""

from __future__ import annotations

import os


def is_wayland() -> bool:
    if os.environ.get("WAYLAND_DISPLAY"):
        return True
    return os.environ.get("XDG_SESSION_TYPE", "").lower() == "wayland"


WAYLAND_EXPLANATION = (
    "Diese Funktion braucht X11. Unter Wayland gibt es dafuer keine "
    "allgemeine Schnittstelle, die eine gewoehnliche Anwendung nutzen "
    "koennte - das ist eine bewusste Design-Entscheidung von Wayland, keine "
    "fehlende Funktion von QuickOCR.\n\n"
    "Falls verfuegbar, in den Anmeldeoptionen deines Login-Managers eine "
    "Sitzung mit \"X11\" oder \"Xorg\" im Namen waehlen (nicht \"Wayland\")."
)
