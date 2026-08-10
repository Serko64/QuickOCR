"""Notifications and error dialogs.

Success messages go through the tray notification: it doesn't steal focus.
Errors get a real dialog - otherwise there's no way to explain what to do.
"""

from __future__ import annotations

import logging

from PySide6.QtCore import QCoreApplication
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
        # Show warnings even with notifications disabled - they explain why
        # nothing is happening right now.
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


def question(title: str, message: str, ok_label: str, cancel_label: str | None = None) -> bool:
    box = QMessageBox()
    box.setWindowIcon(app_icon())
    box.setWindowTitle(f"{APP_NAME} - {title}")
    box.setIcon(QMessageBox.Icon.Question)
    box.setText(message)
    accept = box.addButton(ok_label, QMessageBox.ButtonRole.AcceptRole)
    box.addButton(
        cancel_label or QCoreApplication.translate("Notify", "Abbrechen"),
        QMessageBox.ButtonRole.RejectRole,
    )
    box.exec()
    return box.clickedButton() is accept
