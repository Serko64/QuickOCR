"""Benachrichtigungen und Fehlerdialoge.

Erfolgsmeldungen laufen ueber die Tray-Benachrichtigung: sie stiehlt keinen
Fokus. Fehler bekommen einen echten Dialog - sonst laesst sich nicht erklaeren,
was zu tun ist.
"""

from __future__ import annotations

import logging

from PySide6.QtWidgets import QMessageBox, QSystemTrayIcon

from quickocr import APP_NAME
from quickocr.ui.icons import app_icon

log = logging.getLogger(__name__)


class Notifier:
    def __init__(self, tray: QSystemTrayIcon, enabled: bool = True) -> None:
        self._tray = tray
        self.enabled = enabled

    def set_enabled(self, enabled: bool) -> None:
        self.enabled = enabled

    def info(self, title: str, message: str, msecs: int = 2500) -> None:
        if not self.enabled:
            return
        self._show(title, message, QSystemTrayIcon.MessageIcon.Information, msecs)

    def warn(self, title: str, message: str, msecs: int = 4000) -> None:
        # Warnungen auch bei abgeschalteten Benachrichtigungen zeigen - sie
        # erklaeren, warum gerade nichts passiert ist.
        self._show(title, message, QSystemTrayIcon.MessageIcon.Warning, msecs)

    def _show(self, title: str, message: str, icon, msecs: int) -> None:
        if self._tray is None or not QSystemTrayIcon.supportsMessages():
            log.info("%s: %s", title, message)
            return
        self._tray.showMessage(title, message, icon, msecs)


def error_dialog(title: str, message: str, detail: str = "") -> None:
    box = QMessageBox()
    box.setWindowIcon(app_icon())
    box.setWindowTitle(f"{APP_NAME} - {title}")
    box.setIcon(QMessageBox.Icon.Warning)
    box.setText(message)
    if detail:
        box.setDetailedText(detail)
    box.setStandardButtons(QMessageBox.StandardButton.Ok)
    box.exec()


def question(title: str, message: str, ok_label: str, cancel_label: str = "Abbrechen") -> bool:
    box = QMessageBox()
    box.setWindowIcon(app_icon())
    box.setWindowTitle(f"{APP_NAME} - {title}")
    box.setIcon(QMessageBox.Icon.Question)
    box.setText(message)
    accept = box.addButton(ok_label, QMessageBox.ButtonRole.AcceptRole)
    box.addButton(cancel_label, QMessageBox.ButtonRole.RejectRole)
    box.exec()
    return box.clickedButton() is accept
