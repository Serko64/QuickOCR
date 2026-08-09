"""Orchestrierung: verdrahtet Hotkey, Aufnahme, Overlay, OCR und Zwischenablage.

Der komplette Ablauf einer Erfassung:

    Hotkey  ->  Berechtigung pruefen  ->  alle Monitore aufnehmen (Freeze-Frame)
            ->  Overlay mit dem eingefrorenen Bild  ->  Auswahl
            ->  Ausschnitt aus den Buffern zusammensetzen
            ->  OCR im Worker-Thread  ->  Text  ->  Zwischenablage

Aufgenommen wird *vor* dem Overlay: sonst wuerde sich das Overlay selbst
mitfotografieren.
"""

from __future__ import annotations

import logging

import cv2
import numpy as np
from PySide6.QtCore import QObject, Qt, QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication, QSystemTrayIcon

from quickocr import APP_NAME
from quickocr.core.clipboard import manager as clipboard
from quickocr.core.config.settings import Settings
from quickocr.core.geometry import Rect, ScreenInfo, VirtualDesktop
from quickocr.core.ocr import layout
from quickocr.core.ocr.engine import OcrResult, clear_model_cache
from quickocr.core.ocr.worker import OcrService
from quickocr.core.preprocessing.pipeline import PreprocessReport
from quickocr.platform import factory
from quickocr.platform.base import CapturedScreen, Hotkey, HotkeyError
from quickocr.ui import notify
from quickocr.ui.overlay.selector import SelectionOverlay
from quickocr.ui.settings.dialog import SettingsDialog
from quickocr.ui.tray import TrayMenu

log = logging.getLogger(__name__)


def screens_from_qt() -> list[ScreenInfo]:
    """Qt-Bildschirme in unsere plattformneutrale Beschreibung uebersetzen."""
    infos: list[ScreenInfo] = []
    for screen in QGuiApplication.screens():
        geometry = screen.geometry()
        dpr = float(screen.devicePixelRatio())
        infos.append(
            ScreenInfo(
                name=screen.name(),
                logical=Rect(geometry.x(), geometry.y(), geometry.width(), geometry.height()),
                dpr=dpr,
                # Vorlaeufige Annahme; die Capture-Schicht ersetzt sie durch die
                # tatsaechliche Buffergroesse.
                physical_size=(
                    int(round(geometry.width() * dpr)),
                    int(round(geometry.height() * dpr)),
                ),
            )
        )
    return infos


def compose_selection(captures: list[CapturedScreen], selection: Rect) -> np.ndarray | None:
    """Ausschnitt aus den Monitor-Buffern zu einem Bild zusammensetzen.

    Bei einer Auswahl auf einem einzigen Monitor ist das ein reiner Crop. Geht
    die Auswahl ueber eine Monitorgrenze, werden die Teile auf die Aufloesung
    des schaerfsten beteiligten Monitors gebracht und zusammengesetzt - sonst
    passten Retina- und Nicht-Retina-Anteil nicht aneinander.
    """
    if not captures:
        return None

    desktop = VirtualDesktop([c.screen for c in captures])
    parts = desktop.split(selection)
    if not parts:
        return None

    by_name = {c.screen.name: c.image for c in captures}

    if len(parts) == 1:
        part = parts[0]
        image = by_name.get(part.screen.name)
        if image is None:
            return None
        crop = image[
            part.source.y : part.source.bottom, part.source.x : part.source.right
        ]
        return np.ascontiguousarray(crop) if crop.size else None

    width, height = desktop.output_size(selection)
    if width <= 0 or height <= 0:
        return None

    canvas = np.zeros((height, width, 3), dtype=np.uint8)
    for part in parts:
        image = by_name.get(part.screen.name)
        if image is None:
            continue
        crop = image[part.source.y : part.source.bottom, part.source.x : part.source.right]
        if crop.size == 0:
            continue
        if (crop.shape[1], crop.shape[0]) != (part.dest.w, part.dest.h):
            crop = cv2.resize(
                crop, (part.dest.w, part.dest.h), interpolation=cv2.INTER_LANCZOS4
            )
        canvas[part.dest.y : part.dest.bottom, part.dest.x : part.dest.right] = crop

    return canvas


def looks_black(image: np.ndarray) -> bool:
    """Erkennt einen komplett schwarzen Ausschnitt.

    Das ist der typische Fingerabdruck einer fehlenden Aufnahmeberechtigung
    (macOS) oder eines gegen Aufnahme geschuetzten Fensters (Windows) - beides
    Faelle, in denen die OCR sonst kommentarlos nichts fiende.
    """
    return image is not None and image.size > 0 and bool(image.max() <= 8)


class QuickOcrApp(QObject):
    def __init__(self, settings: Settings, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._settings = settings
        self._captures: list[CapturedScreen] = []
        self._settings_dialog: SettingsDialog | None = None
        self._permission_warned = False

        self._capture_backend = factory.create_screen_capture()
        self._permissions = factory.create_permissions()
        self._autostart = factory.create_autostart()

        self._tray = TrayMenu(settings, self)
        self._notifier = notify.Notifier(self._tray.tray, settings.show_notifications)

        self._overlay = SelectionOverlay(self)
        self._overlay.selected.connect(self._on_selection)
        self._overlay.cancelled.connect(self._on_cancelled)

        self._ocr = OcrService(settings, self)
        self._ocr.finished.connect(self._on_ocr_finished)
        self._ocr.failed.connect(self._on_ocr_failed)
        self._ocr.progress.connect(self._tray.set_status)
        self._ocr.ready.connect(lambda: self._tray.set_status("Bereit"))

        self._hotkey_backend = factory.create_hotkey_backend()
        self._hotkey_backend.set_callback(self.start_capture)

        self._tray.capture_requested.connect(self.start_capture)
        self._tray.settings_requested.connect(self.open_settings)
        self._tray.quit_requested.connect(self.quit)
        self._tray.tier_selected.connect(self._on_tier_selected)
        self._tray.language_selected.connect(self._on_language_selected)
        self._tray.last_result_requested.connect(self._copy_last_again)

    # --------------------------------------------------------------- Start

    def start(self) -> None:
        self._tray.show()
        self._apply_hotkey(self._settings.hotkey, announce=False)

        if self._settings.preload_model:
            # Erst nachdem die UI steht - sonst verzoegert der Modellstart das
            # Erscheinen des Tray-Symbols.
            QTimer.singleShot(400, self._ocr.preload)
        else:
            self._tray.set_status("Bereit")

        self._check_permissions_early()

        try:
            shortcut = Hotkey.parse(self._settings.hotkey).display
        except HotkeyError:
            shortcut = self._settings.hotkey
        self._notifier.info(
            f"{APP_NAME} laeuft",
            f"{shortcut} druecken, um Text vom Bildschirm zu erfassen.",
        )

    def _check_permissions_early(self) -> None:
        """Auf macOS moeglichst frueh nach der Aufnahmeberechtigung fragen.

        Fehlt sie, liefert das System stillschweigend ein Bild ohne Fenster -
        die Erkennung findet dann einfach nichts, ohne dass ein Fehler auftraet.
        """
        if self._permissions.check_screen_capture():
            return
        self._permissions.request_screen_capture()
        QTimer.singleShot(1500, self._warn_missing_permission)

    def _warn_missing_permission(self) -> None:
        if self._permissions.check_screen_capture() or self._permission_warned:
            return
        self._permission_warned = True
        if notify.question(
            "Berechtigung fehlt",
            self._permissions.explain("screen_capture"),
            "Systemeinstellungen oeffnen",
            "Spaeter",
        ):
            self._permissions.open_settings("screen_capture")

    # ------------------------------------------------------------ Erfassen

    def start_capture(self) -> None:
        if self._overlay.active:
            log.debug("Auswahl laeuft bereits")
            return
        if self._ocr.busy:
            self._notifier.warn(APP_NAME, "Eine Erkennung laeuft noch - kurz warten.")
            return

        if not self._permissions.check_screen_capture():
            self._permission_warned = False
            self._warn_missing_permission()
            return

        screens = screens_from_qt()
        if not screens:
            notify.error_dialog("Kein Bildschirm", "Es wurde kein Bildschirm gefunden.")
            return

        try:
            self._captures = self._capture_backend.capture_all(screens)
        except Exception as exc:
            log.exception("Bildschirmaufnahme fehlgeschlagen")
            notify.error_dialog(
                "Aufnahme fehlgeschlagen",
                "Der Bildschirm konnte nicht aufgenommen werden.",
                str(exc),
            )
            return

        if not self._captures:
            notify.error_dialog(
                "Aufnahme fehlgeschlagen",
                "Es konnte kein Bildschirminhalt aufgenommen werden.",
            )
            return

        self._tray.set_status("Bereich auswaehlen ...")
        self._overlay.show(self._captures)

    def _on_cancelled(self) -> None:
        self._captures = []
        self._tray.set_status("Bereit")

    def _on_selection(self, selection: Rect) -> None:
        image = compose_selection(self._captures, selection)
        self._captures = []

        if image is None or image.size == 0:
            self._tray.set_status("Bereit")
            self._notifier.warn(APP_NAME, "Der ausgewaehlte Bereich war leer.")
            return

        if looks_black(image):
            self._tray.set_status("Bereit")
            # macOS: fast immer die fehlende Bildschirmaufnahme-Berechtigung.
            # Windows/Linux: kein Berechtigungskonzept dahinter, sondern ein
            # einzelnes Fenster, das sich gegen Aufnahme sperrt (Windows) oder
            # eine Wayland/XWayland-Eigenheit (Linux) - "black_capture" deckt
            # beides ab und faellt bei fehlender spezifischer Erklaerung auf
            # eine allgemeine Meldung zurueck.
            kind = "screen_capture" if factory.IS_MACOS else "black_capture"
            notify.error_dialog(
                "Bereich nicht lesbar",
                "Der aufgenommene Bereich ist vollstaendig schwarz.",
                self._permissions.explain(kind),
            )
            return

        log.info("Ausschnitt %dx%d px -> OCR", image.shape[1], image.shape[0])
        self._tray.set_status("Text wird erkannt ...")
        self._tray.set_busy(True)
        if not self._ocr.recognize(image):
            self._tray.set_busy(False)
            self._tray.set_status("Bereit")

    # ------------------------------------------------------------ Ergebnis

    def _on_ocr_finished(self, result: OcrResult, report: PreprocessReport) -> None:
        self._tray.set_busy(False)
        self._tray.set_status("Bereit")

        if result.is_empty:
            self._notifier.warn(
                APP_NAME,
                "In diesem Bereich wurde kein Text gefunden. "
                "Versuche einen groesseren Ausschnitt oder ein genaueres Modell.",
            )
            return

        text = layout.normalize(layout.assemble(result.lines, self._settings.join_lines))
        self._tray.set_last_text(text)

        log.info(
            "OCR fertig: %d Zeilen, %d Zeichen, %d ms (Aufbereitung: %s)",
            len(result.lines),
            len(text),
            result.duration_ms,
            report.summary,
        )

        if not self._settings.auto_copy:
            self._notifier.info(
                APP_NAME,
                f"{len(text)} Zeichen erkannt - ueber das Menue kopierbar.",
            )
            return

        if clipboard.copy_text(text):
            preview = text.strip().splitlines()[0][:60] if text.strip() else ""
            self._notifier.info(
                f"Text kopiert  ({result.duration_ms} ms)",
                preview or f"{len(text)} Zeichen in der Zwischenablage.",
            )

    def _on_ocr_failed(self, message: str) -> None:
        self._tray.set_busy(False)
        self._tray.set_status("Bereit")
        notify.error_dialog("Texterkennung fehlgeschlagen", message)

    def _copy_last_again(self) -> None:
        if self._tray.last_text and clipboard.copy_text(self._tray.last_text):
            self._notifier.info(APP_NAME, "Letztes Ergebnis erneut kopiert.")

    # ---------------------------------------------------------- Einstellungen

    def open_settings(self) -> None:
        if self._settings_dialog is not None:
            self._settings_dialog.raise_()
            self._settings_dialog.activateWindow()
            return

        dialog = SettingsDialog(self._settings)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        dialog.settings_saved.connect(self.apply_settings)
        dialog.cache_cleared.connect(self._clear_cache)
        dialog.destroyed.connect(self._on_settings_closed)
        self._settings_dialog = dialog
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()

    def _on_settings_closed(self) -> None:
        self._settings_dialog = None

    def apply_settings(self, settings: Settings) -> None:
        previous = self._settings
        self._settings = settings

        try:
            settings.save()
        except OSError as exc:
            log.exception("Einstellungen nicht speicherbar")
            notify.error_dialog(
                "Einstellungen nicht gespeichert",
                "Die Einstellungen konnten nicht auf die Festplatte geschrieben "
                "werden. Sie gelten bis zum Beenden von QuickOCR.",
                str(exc),
            )

        if settings.hotkey != previous.hotkey:
            self._apply_hotkey(settings.hotkey, announce=True, fallback=previous.hotkey)

        if settings.launch_at_login != previous.launch_at_login:
            self._apply_autostart(settings.launch_at_login)

        self._notifier.set_enabled(settings.show_notifications)
        self._tray.update_settings(settings)
        self._ocr.update_settings(settings)

    def _on_tier_selected(self, tier: str) -> None:
        updated = self._settings.copy()
        updated.model_tier = tier
        self.apply_settings(updated)
        self._notifier.info(APP_NAME, f"Modell: {updated.model_tier}")

    def _on_language_selected(self, language: str) -> None:
        updated = self._settings.copy()
        updated.language = language
        self.apply_settings(updated)

    def _apply_hotkey(self, text: str, announce: bool, fallback: str | None = None) -> None:
        try:
            hotkey = Hotkey.parse(text)
            self._hotkey_backend.register(hotkey)
        except HotkeyError as exc:
            log.warning("Hotkey %r nicht registrierbar: %s", text, exc)
            # Bewusst kein modaler Dialog: waehrend start() laeuft die Qt-
            # Event-Loop noch nicht (app.exec() kommt erst danach), und ein
            # QMessageBox.exec() haelt an dieser Stelle den gesamten Start an,
            # bis jemand einen Dialog wegklickt, der leicht unbemerkt bleibt -
            # von aussen sieht das wie eine haengende App ohne Tray-Icon aus.
            # Die Tray-Benachrichtigung blockiert nicht und bleibt sichtbar,
            # bis der Nutzer sich um eine andere Kombination kuemmert.
            self._notifier.warn(
                "Tastenkombination nicht verfuegbar",
                f"{text}: {exc}",
            )
            if fallback and fallback != text:
                self._settings.hotkey = fallback
                self._tray.update_settings(self._settings)
                self._apply_hotkey(fallback, announce=False)
            return

        if announce:
            self._notifier.info(APP_NAME, f"Neue Tastenkombination: {hotkey.display}")

    def _apply_autostart(self, enabled: bool) -> None:
        try:
            self._autostart.enable() if enabled else self._autostart.disable()
        except Exception as exc:
            log.exception("Autostart nicht aenderbar")
            notify.error_dialog(
                "Autostart nicht aenderbar",
                "Der Autostart-Eintrag konnte nicht angelegt bzw. entfernt werden.",
                str(exc),
            )

    def _clear_cache(self) -> None:
        if not notify.question(
            "Modell-Cache loeschen",
            "Alle heruntergeladenen OCR-Modelle werden entfernt. Beim naechsten "
            "Erfassen laedt QuickOCR sie erneut herunter - dafuer ist einmalig "
            "eine Internetverbindung noetig.",
            "Loeschen",
        ):
            return

        self._ocr.update_settings(self._settings)  # Engine loslassen
        removed = clear_model_cache()
        self._notifier.info(APP_NAME, f"{removed} Dateien aus dem Cache entfernt.")

    # --------------------------------------------------------------- Ende

    def quit(self) -> None:
        log.info("QuickOCR wird beendet")
        try:
            self._hotkey_backend.unregister()
        except Exception:  # pragma: no cover
            log.exception("Hotkey nicht sauber freigegeben")

        self._ocr.stop()

        close = getattr(self._capture_backend, "close", None)
        if callable(close):
            close()

        self._tray.hide()
        QApplication.quit()


def system_tray_available() -> bool:
    return QSystemTrayIcon.isSystemTrayAvailable()
