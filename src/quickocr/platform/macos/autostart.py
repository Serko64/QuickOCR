"""Autostart unter macOS via LaunchAgent.

Ein LaunchAgent-Plist in ``~/Library/LaunchAgents`` funktioniert sowohl fuer die
gebaute ``.app`` als auch beim Start aus dem Quellcode und braucht keine
zusaetzlichen Berechtigungen. ``SMAppService`` waere die modernere API, setzt
aber eine signierte App voraus - der LaunchAgent bleibt damit der Weg, der in
beiden Faellen zuverlaessig greift.
"""

from __future__ import annotations

import logging
import plistlib
import subprocess
import sys
from pathlib import Path

log = logging.getLogger(__name__)

LABEL = "com.quickocr.launcher"


def _plist_path() -> Path:
    return Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist"


def _program_arguments() -> list[str]:
    if getattr(sys, "frozen", False):
        executable = Path(sys.executable).resolve()
        # In einem .app-Bundle den Bundle-Pfad ueber `open` starten, damit macOS
        # die App korrekt als GUI-Programm behandelt (Menu Bar, Berechtigungen).
        for parent in executable.parents:
            if parent.suffix == ".app":
                return ["/usr/bin/open", "-a", str(parent)]
        return [str(executable)]
    return [sys.executable, "-m", "quickocr"]


class MacAutostart:
    def is_enabled(self) -> bool:
        return _plist_path().exists()

    def enable(self) -> None:
        path = _plist_path()
        path.parent.mkdir(parents=True, exist_ok=True)

        payload = {
            "Label": LABEL,
            "ProgramArguments": _program_arguments(),
            "RunAtLoad": True,
            # Nicht neu starten, wenn der Nutzer die App bewusst beendet.
            "KeepAlive": False,
            "ProcessType": "Interactive",
        }
        with path.open("wb") as fh:
            plistlib.dump(payload, fh)

        self._launchctl("load", str(path))
        log.info("Autostart aktiviert: %s", path)

    def disable(self) -> None:
        path = _plist_path()
        if not path.exists():
            return
        self._launchctl("unload", str(path))
        path.unlink(missing_ok=True)
        log.info("Autostart deaktiviert")

    @staticmethod
    def _launchctl(action: str, path: str) -> None:
        try:
            subprocess.run(
                ["/bin/launchctl", action, "-w", path],
                check=False,
                capture_output=True,
                timeout=10,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:  # pragma: no cover
            # Der Plist liegt bereits - beim naechsten Anmelden greift er ohnehin.
            log.warning("launchctl %s fehlgeschlagen: %s", action, exc)
