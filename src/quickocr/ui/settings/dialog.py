"""Einstellungsdialog.

Der Dialog arbeitet auf einer Kopie der Settings; erst "Speichern" uebernimmt
sie. Dadurch laesst sich jederzeit gefahrlos abbrechen, ohne dass ein halb
angewandter Zustand zurueckbleibt.
"""

from __future__ import annotations

import logging

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from quickocr import APP_NAME, APP_VERSION
from quickocr.core.config.settings import Settings, cache_dir, config_path
from quickocr.core.ocr import models as model_registry
from quickocr.platform.base import Hotkey, HotkeyError
from quickocr.ui.icons import app_icon
from quickocr.ui.settings.hotkey_edit import HotkeyEdit

log = logging.getLogger(__name__)


def _hint(text: str) -> QLabel:
    label = QLabel(text)
    label.setWordWrap(True)
    label.setStyleSheet("color: palette(mid); font-size: 11px;")
    return label


class SettingsDialog(QDialog):
    """Aenderungen werden erst beim Speichern per `settings_saved` verteilt."""

    settings_saved = Signal(object)
    cache_cleared = Signal()

    def __init__(self, settings: Settings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._settings = settings.copy()

        self.setWindowTitle(f"{APP_NAME} - Einstellungen")
        self.setWindowIcon(app_icon())
        self.setMinimumWidth(480)

        tabs = QTabWidget()
        tabs.addTab(self._general_tab(), "Allgemein")
        tabs.addTab(self._ocr_tab(), "Texterkennung")
        tabs.addTab(self._advanced_tab(), "Erweitert")
        tabs.addTab(self._about_tab(), "Ueber")

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Speichern")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Abbrechen")
        buttons.accepted.connect(self._on_save)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(tabs)
        layout.addWidget(buttons)

    # ------------------------------------------------------------ Register

    def _general_tab(self) -> QWidget:
        page = QWidget()
        form = QFormLayout(page)

        self._hotkey_edit = HotkeyEdit(self._settings.hotkey)
        form.addRow("Tastenkombination", self._hotkey_edit)
        form.addRow("", _hint("Wirkt systemweit, auch wenn QuickOCR im Hintergrund laeuft."))

        self._auto_copy = QCheckBox("Erkannten Text automatisch in die Zwischenablage kopieren")
        self._auto_copy.setChecked(self._settings.auto_copy)
        form.addRow(self._auto_copy)

        self._notifications = QCheckBox("Benachrichtigung nach erfolgreicher Erkennung")
        self._notifications.setChecked(self._settings.show_notifications)
        form.addRow(self._notifications)

        self._autostart = QCheckBox("QuickOCR beim Anmelden starten")
        self._autostart.setChecked(self._settings.launch_at_login)
        form.addRow(self._autostart)

        return page

    def _ocr_tab(self) -> QWidget:
        page = QWidget()
        form = QFormLayout(page)

        self._tier = QComboBox()
        for key, tier in model_registry.MODEL_TIERS.items():
            self._tier.addItem(tier.label, key)
        self._tier.setCurrentIndex(max(0, self._tier.findData(self._settings.model_tier)))
        self._tier.currentIndexChanged.connect(self._update_tier_hint)
        form.addRow("Modell", self._tier)

        self._tier_hint = _hint("")
        form.addRow("", self._tier_hint)

        self._language = QComboBox()
        for key, pack in model_registry.LANGUAGE_PACKS.items():
            self._language.addItem(pack.label, key)
        self._language.setCurrentIndex(max(0, self._language.findData(self._settings.language)))
        self._language.currentIndexChanged.connect(self._update_tier_hint)
        form.addRow("Sprache", self._language)

        self._preprocessing = QComboBox()
        self._preprocessing.addItem("Automatisch (empfohlen)", "auto")
        self._preprocessing.addItem("Aus", "off")
        self._preprocessing.addItem("Immer alle Schritte", "force")
        self._preprocessing.setCurrentIndex(
            max(0, self._preprocessing.findData(self._settings.preprocessing_mode))
        )
        form.addRow("Bildaufbereitung", self._preprocessing)
        form.addRow(
            "",
            _hint(
                "Automatisch skaliert kleine Schrift hoch und hebt den Kontrast nur "
                "dann an, wenn die Vorlage es braucht."
            ),
        )

        self._join_lines = QComboBox()
        self._join_lines.addItem("Intelligent (Absaetze zusammenfassen)", "smart")
        self._join_lines.addItem("Zeilen originalgetreu behalten", "newline")
        self._join_lines.addItem("Alles in eine Zeile", "space")
        self._join_lines.setCurrentIndex(
            max(0, self._join_lines.findData(self._settings.join_lines))
        )
        form.addRow("Zeilenumbrueche", self._join_lines)

        self._update_tier_hint()
        return page

    def _advanced_tab(self) -> QWidget:
        page = QWidget()
        form = QFormLayout(page)

        self._preload = QCheckBox("Modell beim Start vorladen")
        self._preload.setChecked(self._settings.preload_model)
        form.addRow(self._preload)
        form.addRow(
            "",
            _hint(
                "Macht die erste Erkennung genauso schnell wie jede weitere, "
                "belegt dafuer dauerhaft etwas Arbeitsspeicher."
            ),
        )

        self._provider = QComboBox()
        self._provider.addItem("Automatisch", "auto")
        self._provider.addItem("Nur CPU", "cpu")
        self._provider.addItem("GPU bevorzugen", "gpu")
        self._provider.setCurrentIndex(
            max(0, self._provider.findData(self._settings.execution_provider))
        )
        form.addRow("Berechnung", self._provider)

        clear_button = QPushButton("Modell-Cache loeschen")
        clear_button.clicked.connect(self.cache_cleared)
        form.addRow(clear_button)
        form.addRow("", _hint(f"Cache: {cache_dir()}"))
        form.addRow("", _hint(f"Einstellungen: {config_path()}"))

        return page

    def _about_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        title = QLabel(f"<b>{APP_NAME}</b> {APP_VERSION}")
        title.setTextFormat(Qt.TextFormat.RichText)
        layout.addWidget(title)

        layout.addWidget(
            _hint(
                "Bildschirmtext erkennen und in die Zwischenablage kopieren.\n\n"
                "Die Texterkennung laeuft vollstaendig lokal auf diesem Geraet. "
                "Es werden keine Screenshots und keine Texte an einen Server "
                "gesendet - nach dem einmaligen Modell-Download arbeitet "
                "QuickOCR komplett offline.\n\n"
                "Modelle: PaddleOCR (PP-OCRv5 / PP-OCRv6) im ONNX-Format, "
                "ausgefuehrt mit ONNX Runtime. Lizenz Apache 2.0.\n\n"
                "QuickOCR selbst steht ebenfalls unter der Apache-2.0-Lizenz."
            )
        )
        layout.addStretch(1)
        return page

    # -------------------------------------------------------------- Logik

    def _update_tier_hint(self) -> None:
        tier_key = self._tier.currentData()
        language_key = self._language.currentData()
        tier = model_registry.MODEL_TIERS.get(tier_key)
        if tier is None:
            return

        text = tier.description
        resolved = model_registry.resolve(tier_key, language_key)
        if resolved.notes:
            text += "\n\nHinweis: " + " ".join(resolved.notes)
        self._tier_hint.setText(text)

    def _on_save(self) -> None:
        hotkey_text = self._hotkey_edit.value()
        try:
            Hotkey.parse(hotkey_text)
        except HotkeyError as exc:
            self._hotkey_edit.setFocus()
            self._tier_hint.setText(f"Tastenkombination ungueltig: {exc}")
            return

        self._settings.hotkey = hotkey_text
        self._settings.auto_copy = self._auto_copy.isChecked()
        self._settings.show_notifications = self._notifications.isChecked()
        self._settings.launch_at_login = self._autostart.isChecked()
        self._settings.model_tier = self._tier.currentData()
        self._settings.language = self._language.currentData()
        self._settings.preprocessing_mode = self._preprocessing.currentData()
        self._settings.join_lines = self._join_lines.currentData()
        self._settings.preload_model = self._preload.isChecked()
        self._settings.execution_provider = self._provider.currentData()
        self._settings.validate()

        self.settings_saved.emit(self._settings)
        self.accept()
