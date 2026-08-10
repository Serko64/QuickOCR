"""Permissions on Linux.

X11 has no consent system for screen capture or global hotkeys - a normal
process is allowed to do both without prompting. The only "permission" that
plays a role here isn't really one: it's the question of whether an X11
session is even running. Under Wayland there's no dialog to unlock - that's
why `explain()` explains the session issue instead of pointing at a system
setting.
"""

from __future__ import annotations

from PySide6.QtCore import QCoreApplication

from quickocr.platform.linux.session import is_wayland, wayland_explanation


class LinuxPermissions:
    def check_screen_capture(self) -> bool:
        return not is_wayland()

    def request_screen_capture(self) -> None:
        return None  # nothing to request - purely a session question

    def check_accessibility(self) -> bool:
        return True

    def open_settings(self, kind: str) -> None:
        return None  # no system dialog for this - see explain()

    def explain(self, kind: str) -> str:
        if kind == "screen_capture":
            return QCoreApplication.translate(
                "Permissions", "QuickOCR braucht X11 fuer die Bildschirmaufnahme.\n\n{0}"
            ).format(wayland_explanation())
        if kind == "accessibility":
            return wayland_explanation()
        if kind == "black_capture":
            return QCoreApplication.translate(
                "Permissions",
                "Der aufgenommene Bereich ist schwarz. Unter X11 deutet das "
                "meist auf ein Fenster mit eigener GPU-Ueberlagerung hin (z.B. "
                "manche Videoplayer oder Spiele mit VDPAU/VA-API-Overlay), das "
                "sich nicht auf normalem Weg mitaufnehmen laesst.\n\n"
                "Laeuft die Sitzung ueber XWayland, kann das auch an der "
                "Wayland-Kompatibilitaetsschicht liegen - eine echte X11-"
                "Sitzung ist dann zuverlaessiger.",
            )
        return QCoreApplication.translate(
            "Permissions", "Unter Linux (X11) sind keine zusaetzlichen Berechtigungen noetig."
        )
