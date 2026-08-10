"""Tray icon (Windows) / menu bar entry (macOS).

Qt maps both onto `QSystemTrayIcon` - on macOS it automatically shows up in
the menu bar. There is deliberately no main window.
"""

from __future__ import annotations

import logging

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QAction, QActionGroup
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from quickocr import APP_NAME, APP_VERSION
from quickocr.core.config.settings import Settings
from quickocr.core.ocr import models as model_registry
from quickocr.core.ocr.models import tr_language_label, tr_tier_description, tr_tier_label
from quickocr.platform.base import Hotkey, HotkeyError
from quickocr.ui.icons import tray_icon

log = logging.getLogger(__name__)


class TrayMenu(QObject):
    capture_requested = Signal()
    settings_requested = Signal()
    quit_requested = Signal()
    tier_selected = Signal(str)
    language_selected = Signal(str)
    last_result_requested = Signal()

    def __init__(self, settings: Settings, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._settings = settings
        self._last_text = ""

        self.tray = QSystemTrayIcon(tray_icon(), self)
        self.tray.setToolTip(APP_NAME)
        self.tray.activated.connect(self._on_activated)

        self._menu = QMenu()
        self._build_menu()
        self.tray.setContextMenu(self._menu)

    def show(self) -> None:
        self.tray.show()

    def hide(self) -> None:
        self.tray.hide()

    # --------------------------------------------------------------- Building

    def _build_menu(self) -> None:
        self._capture_action = QAction(self.tr("Text erfassen"), self)
        self._capture_action.triggered.connect(self.capture_requested)
        self._menu.addAction(self._capture_action)

        self._copy_again = QAction(self.tr("Letztes Ergebnis erneut kopieren"), self)
        self._copy_again.setEnabled(False)
        self._copy_again.triggered.connect(self.last_result_requested)
        self._menu.addAction(self._copy_again)

        self._menu.addSeparator()

        model_menu = self._menu.addMenu(self.tr("Modell"))
        self._tier_group = QActionGroup(self)
        self._tier_group.setExclusive(True)
        for key, tier in model_registry.MODEL_TIERS.items():
            action = QAction(tr_tier_label(tier), self, checkable=True)
            action.setData(key)
            action.setToolTip(tr_tier_description(tier))
            action.setChecked(key == self._settings.model_tier)
            action.triggered.connect(lambda _checked, k=key: self.tier_selected.emit(k))
            self._tier_group.addAction(action)
            model_menu.addAction(action)

        language_menu = self._menu.addMenu(self.tr("Sprache"))
        self._language_group = QActionGroup(self)
        self._language_group.setExclusive(True)
        for key, pack in model_registry.LANGUAGE_PACKS.items():
            action = QAction(tr_language_label(pack), self, checkable=True)
            action.setData(key)
            action.setChecked(key == self._settings.language)
            action.triggered.connect(lambda _checked, k=key: self.language_selected.emit(k))
            self._language_group.addAction(action)
            language_menu.addAction(action)

        self._menu.addSeparator()

        settings_action = QAction(self.tr("Einstellungen ..."), self)
        settings_action.triggered.connect(self.settings_requested)
        self._menu.addAction(settings_action)

        self._status_action = QAction("", self)
        self._status_action.setEnabled(False)
        self._menu.addAction(self._status_action)

        self._menu.addSeparator()

        quit_action = QAction(self.tr("{0} beenden").format(APP_NAME), self)
        quit_action.triggered.connect(self.quit_requested)
        self._menu.addAction(quit_action)

        self.update_settings(self._settings)

    # ---------------------------------------------------------------- State

    def update_settings(self, settings: Settings) -> None:
        self._settings = settings

        try:
            shortcut = Hotkey.parse(settings.hotkey).display
        except HotkeyError:
            shortcut = settings.hotkey
        self._capture_action.setText(self.tr("Text erfassen\t{0}").format(shortcut))
        self.tray.setToolTip(f"{APP_NAME} {APP_VERSION}  ·  {shortcut}")

        for action in self._tier_group.actions():
            action.setChecked(action.data() == settings.model_tier)
        for action in self._language_group.actions():
            action.setChecked(action.data() == settings.language)

    def set_status(self, text: str) -> None:
        self._status_action.setText(text)
        self._status_action.setVisible(bool(text))

    def set_busy(self, busy: bool) -> None:
        self._capture_action.setEnabled(not busy)

    def set_last_text(self, text: str) -> None:
        self._last_text = text
        self._copy_again.setEnabled(bool(text))
        if text:
            preview = text.strip().splitlines()[0][:40] if text.strip() else ""
            self._copy_again.setText(
                self.tr("Letztes Ergebnis erneut kopieren  ({0}…)").format(preview) if preview
                else self.tr("Letztes Ergebnis erneut kopieren")
            )

    @property
    def last_text(self) -> str:
        return self._last_text

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        # A double-click on the icon starts a capture directly. On macOS a
        # single click always opens the menu - that's handled by the system.
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.capture_requested.emit()
