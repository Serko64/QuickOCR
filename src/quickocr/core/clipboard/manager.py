"""Clipboard access.

Qt handles Unicode correctly in both directions; the only pitfall is the
line-ending convention. Windows applications expect CRLF in the clipboard,
otherwise multi-line text ends up as a single line in e.g. Notepad.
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
    """Put text on the clipboard. Returns False if there was nothing to copy."""
    if not text:
        return False

    clipboard = QGuiApplication.clipboard()
    if clipboard is None:  # pragma: no cover - only without a QGuiApplication
        log.error("No clipboard available")
        return False

    payload = _for_platform(text)
    clipboard.setText(payload, QClipboard.Mode.Clipboard)

    # X11/Wayland additionally have the selection buffer; on Windows and
    # macOS this call is a no-op but doesn't hurt.
    if clipboard.supportsSelection():
        clipboard.setText(payload, QClipboard.Mode.Selection)

    log.info("Copied %d characters to the clipboard", len(text))
    return True


def read_text() -> str:
    clipboard = QGuiApplication.clipboard()
    return clipboard.text() if clipboard else ""
