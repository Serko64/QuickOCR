"""Berechtigungen unter Linux.

X11 kennt kein Consent-System fuer Bildschirmaufnahme oder globale Hotkeys -
ein normaler Prozess darf beides ohne Nachfrage. Die einzige "Berechtigung",
die hier ueberhaupt eine Rolle spielt, ist keine im eigentlichen Sinn: es ist
die Frage, ob ueberhaupt eine X11-Sitzung laeuft. Unter Wayland gibt es keinen
Dialog, den man freischalten koennte - deshalb erklaert `explain()` die
Sitzungsfrage statt auf eine Systemeinstellung zu verweisen.
"""

from __future__ import annotations

from quickocr.platform.linux.session import WAYLAND_EXPLANATION, is_wayland


class LinuxPermissions:
    def check_screen_capture(self) -> bool:
        return not is_wayland()

    def request_screen_capture(self) -> None:
        return None  # es gibt nichts anzufordern - reine Sitzungsfrage

    def check_accessibility(self) -> bool:
        return True

    def open_settings(self, kind: str) -> None:
        return None  # kein Systemdialog dafuer - siehe explain()

    def explain(self, kind: str) -> str:
        if kind == "screen_capture":
            return f"QuickOCR braucht X11 fuer die Bildschirmaufnahme.\n\n{WAYLAND_EXPLANATION}"
        if kind == "accessibility":
            return WAYLAND_EXPLANATION
        if kind == "black_capture":
            return (
                "Der aufgenommene Bereich ist schwarz. Unter X11 deutet das "
                "meist auf ein Fenster mit eigener GPU-Ueberlagerung hin (z.B. "
                "manche Videoplayer oder Spiele mit VDPAU/VA-API-Overlay), das "
                "sich nicht auf normalem Weg mitaufnehmen laesst.\n\n"
                "Laeuft die Sitzung ueber XWayland, kann das auch an der "
                "Wayland-Kompatibilitaetsschicht liegen - eine echte X11-"
                "Sitzung ist dann zuverlaessiger."
            )
        return "Unter Linux (X11) sind keine zusaetzlichen Berechtigungen noetig."
