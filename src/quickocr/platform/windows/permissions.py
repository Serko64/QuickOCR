"""Permissions on Windows.

Windows has no consent system for screen capture or global hotkeys - both are
allowed to a normal user process without prompting. This class therefore just
fulfills the protocol and always reports "allowed".

There is a real restriction, though, and it can't be queried: windows marked
``WDA_EXCLUDEFROMCAPTURE`` (Netflix in the browser, some banking apps,
password managers) show up as a black area in the screenshot. `explain()`
catches that with an explanation.
"""

from __future__ import annotations

from PySide6.QtCore import QCoreApplication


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
            return QCoreApplication.translate(
                "Permissions",
                "Der aufgenommene Bereich ist schwarz. Einzelne Programme "
                "(z.B. Videodienste oder Passwortmanager) verbieten es dem "
                "System ausdruecklich, ihre Fenster aufzunehmen - daran kann "
                "QuickOCR nichts aendern.",
            )
        return QCoreApplication.translate(
            "Permissions", "Unter Windows sind keine zusaetzlichen Berechtigungen noetig."
        )
