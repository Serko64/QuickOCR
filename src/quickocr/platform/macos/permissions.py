"""Permissions on macOS.

Two are relevant:

* **Screen recording** - without it, Quartz returns an image of the desktop
  background instead of the windows. The effect is treacherous because
  nothing fails outright; text just never comes out. That's why the
  permission is actively checked before the overlay appears.
* **Accessibility** - only needed if the Carbon hotkey doesn't work and the
  NSEvent fallback kicks in.

``CGRequestScreenCaptureAccess`` shows the system dialog exactly once per
app. After that, the only way forward is System Settings, which
`open_settings()` opens directly.
"""

from __future__ import annotations

import logging
import subprocess

from PySide6.QtCore import QCoreApplication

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
            log.warning("pyobjc missing - cannot check permission")
            return True
        except Exception as exc:  # pragma: no cover
            log.warning("Checking screen recording permission failed: %s", exc)
            return True

    def request_screen_capture(self) -> None:
        try:
            from Quartz import CGRequestScreenCaptureAccess

            CGRequestScreenCaptureAccess()
        except Exception as exc:  # pragma: no cover
            log.warning("Could not show permission dialog: %s", exc)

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
            log.warning("Could not open System Settings: %s", exc)

    def explain(self, kind: str) -> str:
        if kind == "screen_capture":
            return QCoreApplication.translate(
                "Permissions",
                "QuickOCR braucht die Berechtigung zur Bildschirmaufnahme, um "
                "den ausgewaehlten Bereich lesen zu koennen.\n\n"
                "Systemeinstellungen > Datenschutz & Sicherheit > "
                "Bildschirmaufnahme > QuickOCR aktivieren.\n\n"
                "Danach muss QuickOCR einmal neu gestartet werden - macOS "
                "uebernimmt die Aenderung erst beim naechsten Start.\n\n"
                "Die Aufnahme bleibt auf diesem Rechner: die Texterkennung "
                "laeuft vollstaendig lokal, es wird nichts hochgeladen.",
            )
        if kind == "accessibility":
            return QCoreApplication.translate(
                "Permissions",
                "Fuer diese Tastenkombination braucht QuickOCR die "
                "Bedienungshilfen-Berechtigung.\n\n"
                "Systemeinstellungen > Datenschutz & Sicherheit > "
                "Bedienungshilfen > QuickOCR aktivieren.\n\n"
                "Tipp: Die meisten Kombinationen funktionieren auch ohne diese "
                "Berechtigung - probiere eine andere, wenn du sie nicht "
                "erteilen moechtest.",
            )
        return ""
