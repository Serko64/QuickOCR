"""Zwischenablage.

Qt liefert Unicode korrekt in beide Richtungen; die einzige Fallgrube ist die
Zeilenende-Konvention. Windows-Anwendungen erwarten in der Zwischenablage CRLF,
sonst landet mehrzeiliger Text z.B. in Notepad als eine einzige Zeile.
"""

from __future__ import annotations

import logging
import sys

from PySide6.QtGui import QClipboard, QGuiApplication

log = logging.getLogger(__name__)


def _for_platform(text: str) -> str:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    return normalized.replace("\n", "\r\n") if sys.platform == "win32" else normalized


def copy_text(text: str) -> bool:
    """Text in die Zwischenablage legen. False, wenn nichts zu kopieren war."""
    if not text:
        return False

    clipboard = QGuiApplication.clipboard()
    if clipboard is None:  # pragma: no cover - nur ohne QGuiApplication
        log.error("Keine Zwischenablage verfuegbar")
        return False

    payload = _for_platform(text)
    clipboard.setText(payload, QClipboard.Mode.Clipboard)

    # X11/Wayland kennen zusaetzlich die Selection-Ablage; unter Windows und
    # macOS ist der Aufruf ein No-op, schadet dort aber nicht.
    if clipboard.supportsSelection():
        clipboard.setText(payload, QClipboard.Mode.Selection)

    log.info("%d Zeichen in die Zwischenablage kopiert", len(text))
    return True


def read_text() -> str:
    clipboard = QGuiApplication.clipboard()
    return clipboard.text() if clipboard else ""
