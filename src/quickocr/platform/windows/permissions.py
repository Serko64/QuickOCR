"""Berechtigungen unter Windows.

Windows kennt fuer Bildschirmaufnahme und globale Hotkeys kein Consent-System -
beides ist einem normalen Benutzerprozess ohne Nachfrage erlaubt. Diese Klasse
erfuellt darum nur das Protokoll und meldet durchgaengig "erlaubt".

Eine echte Einschraenkung gibt es dennoch, und die kann man nicht abfragen:
Fenster mit ``WDA_EXCLUDEFROMCAPTURE`` (Netflix im Browser, manche
Banking-Apps, Passwortmanager) erscheinen im Screenshot als schwarze Flaeche.
Das faengt `explain()` erklaerend ab.
"""

from __future__ import annotations


class WindowsPermissions:
    def check_screen_capture(self) -> bool:
        return True

    def request_screen_capture(self) -> None:
        return None

    def check_accessibility(self) -> bool:
        return True

    def open_settings(self, kind: str) -> None:
        return None

    def explain(self, kind: str) -> str:
        if kind == "black_capture":
            return (
                "Der aufgenommene Bereich ist schwarz. Einzelne Programme "
                "(z.B. Videodienste oder Passwortmanager) verbieten es dem "
                "System ausdruecklich, ihre Fenster aufzunehmen - daran kann "
                "QuickOCR nichts aendern."
            )
        return "Unter Windows sind keine zusaetzlichen Berechtigungen noetig."
