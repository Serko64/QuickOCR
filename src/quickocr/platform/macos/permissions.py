"""Berechtigungen unter macOS.

Zwei sind relevant:

* **Bildschirmaufnahme** - ohne sie liefert Quartz ein Bild des Schreibtisch-
  hintergrunds statt der Fenster. Der Effekt ist tueckisch, weil nichts
  fehlschlaegt; es kommt nur kein Text heraus. Deshalb wird die Berechtigung
  aktiv geprueft, bevor das Overlay erscheint.
* **Bedienungshilfen** - nur noetig, wenn der Carbon-Hotkey nicht greift und
  der NSEvent-Fallback einspringt.

``CGRequestScreenCaptureAccess`` zeigt den Systemdialog genau einmal pro
Programm. Danach fuehrt nur noch der Weg ueber die Systemeinstellungen, den
`open_settings()` direkt oeffnet.
"""

from __future__ import annotations

import logging
import subprocess

log = logging.getLogger(__name__)

SETTINGS_URLS = {
    "screen_capture": (
        "x-apple.systempreferences:com.apple.preference.security?Privacy_ScreenCapture"
    ),
    "accessibility": (
        "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility"
    ),
}


class MacPermissions:
    def check_screen_capture(self) -> bool:
        try:
            from Quartz import CGPreflightScreenCaptureAccess

            return bool(CGPreflightScreenCaptureAccess())
        except ImportError:
            log.warning("pyobjc fehlt - Berechtigung kann nicht geprueft werden")
            return True
        except Exception as exc:  # pragma: no cover
            log.warning("Pruefung der Aufnahmeberechtigung fehlgeschlagen: %s", exc)
            return True

    def request_screen_capture(self) -> None:
        try:
            from Quartz import CGRequestScreenCaptureAccess

            CGRequestScreenCaptureAccess()
        except Exception as exc:  # pragma: no cover
            log.warning("Berechtigungsdialog nicht anzeigbar: %s", exc)

    def check_accessibility(self) -> bool:
        try:
            from ApplicationServices import AXIsProcessTrusted

            return bool(AXIsProcessTrusted())
        except ImportError:
            return True
        except Exception:  # pragma: no cover
            return True

    def open_settings(self, kind: str) -> None:
        url = SETTINGS_URLS.get(kind)
        if not url:
            return
        try:
            subprocess.run(["/usr/bin/open", url], check=False, timeout=10)
        except (OSError, subprocess.TimeoutExpired) as exc:  # pragma: no cover
            log.warning("Systemeinstellungen nicht zu oeffnen: %s", exc)

    def explain(self, kind: str) -> str:
        if kind == "screen_capture":
            return (
                "QuickOCR braucht die Berechtigung zur Bildschirmaufnahme, um "
                "den ausgewaehlten Bereich lesen zu koennen.\n\n"
                "Systemeinstellungen > Datenschutz & Sicherheit > "
                "Bildschirmaufnahme > QuickOCR aktivieren.\n\n"
                "Danach muss QuickOCR einmal neu gestartet werden - macOS "
                "uebernimmt die Aenderung erst beim naechsten Start.\n\n"
                "Die Aufnahme bleibt auf diesem Rechner: die Texterkennung "
                "laeuft vollstaendig lokal, es wird nichts hochgeladen."
            )
        if kind == "accessibility":
            return (
                "Fuer diese Tastenkombination braucht QuickOCR die "
                "Bedienungshilfen-Berechtigung.\n\n"
                "Systemeinstellungen > Datenschutz & Sicherheit > "
                "Bedienungshilfen > QuickOCR aktivieren.\n\n"
                "Tipp: Die meisten Kombinationen funktionieren auch ohne diese "
                "Berechtigung - probiere eine andere, wenn du sie nicht "
                "erteilen moechtest."
            )
        return ""
